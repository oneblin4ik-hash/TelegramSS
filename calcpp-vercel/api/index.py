"""Vercel serverless entrypoint: приём Telegram webhook + утилиты настройки.

Маршруты (через rewrites в vercel.json):
- POST /webhook  → приём апдейтов Telegram
- GET  /setup    → установка webhook на текущий домен
- GET  /         → health-check
"""

import asyncio
import json
import os
import sys
import urllib.request
from http.server import BaseHTTPRequestHandler
from pathlib import Path

# Делаем корень проекта импортируемым (чтобы работал пакет `bot`).
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from aiogram import Bot, Dispatcher  # noqa: E402
from aiogram.client.default import DefaultBotProperties  # noqa: E402
from aiogram.enums import ParseMode  # noqa: E402
from aiogram.types import Update  # noqa: E402

from bot.config import BOT_TOKEN  # noqa: E402
from bot.db import init_db  # noqa: E402
from bot.handlers import router  # noqa: E402
from bot.storage import JSONFileStorage  # noqa: E402


async def _process(update_data: dict) -> None:
    """Обрабатывает один Telegram-апдейт за вызов функции."""
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=JSONFileStorage())
    dp.include_router(router)
    try:
        try:
            init_db()
        except Exception:  # noqa: BLE001
            pass  # БД best-effort, не блокируем обработку
        await dp.feed_update(bot, Update.model_validate(update_data))
    finally:
        await bot.session.close()


def _set_webhook(host: str) -> dict:
    """Устанавливает webhook на https://{host}/webhook."""
    url = f"https://{host}/webhook"
    api = f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook?url={url}"
    with urllib.request.urlopen(api, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


class handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: str, content_type: str = "text/plain"):
        payload = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if not BOT_TOKEN:
            self._send(500, "BOT_TOKEN не задан в переменных окружения.")
            return
        path = self.path.split("?", 1)[0]
        if path.rstrip("/").endswith("setup"):
            try:
                host = self.headers.get("host", "")
                result = _set_webhook(host)
                self._send(200, json.dumps(result, ensure_ascii=False), "application/json")
            except Exception as e:  # noqa: BLE001
                self._send(500, f"Ошибка установки webhook: {e}")
            return
        self._send(200, "Калькулятор стройности жив 🌿")

    def do_POST(self):
        if not BOT_TOKEN:
            self._send(500, "BOT_TOKEN не задан.")
            return
        try:
            length = int(self.headers.get("content-length", 0))
            raw = self.rfile.read(length) if length else b"{}"
            update_data = json.loads(raw.decode("utf-8"))
            asyncio.run(_process(update_data))
        except Exception as e:  # noqa: BLE001
            # Логируем в консоль Vercel, но Telegram всегда отвечаем 200,
            # чтобы он не зацикливал повторную доставку.
            print(f"[webhook] ошибка обработки: {e}", file=sys.stderr)
        self._send(200, "ok")
