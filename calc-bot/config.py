"""Чтение настроек из .env (токен и Telegram ID владельца)."""

import os

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

_admin_raw = os.getenv("ADMIN_ID", "").strip()
try:
    ADMIN_ID = int(_admin_raw) if _admin_raw else None
except ValueError:
    ADMIN_ID = None
