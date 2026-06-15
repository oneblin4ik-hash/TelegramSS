"""Чтение настроек из окружения (токен и Telegram ID владельца).

Локально значения берутся из файла .env, на Vercel — из переменных окружения
проекта. python-dotenv опционален: если его нет, просто читаем os.environ.
"""

import os

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # noqa: BLE001
    pass

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

_admin_raw = os.getenv("ADMIN_ID", "").strip()
try:
    ADMIN_ID = int(_admin_raw) if _admin_raw else None
except ValueError:
    ADMIN_ID = None
