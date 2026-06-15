"""Локальный запуск бота через long-polling (для разработки и теста).

На Vercel используется webhook (api/index.py). Этот файл нужен, только если
хочешь погонять бота локально:  python run_polling.py
"""

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from bot.config import ADMIN_ID, BOT_TOKEN
from bot.db import init_db
from bot.handlers import router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN не задан. Создай .env (см. .env.example).")
        sys.exit(1)
    if not ADMIN_ID:
        logger.warning("ADMIN_ID не задан — уведомления владельцу приходить не будут.")

    init_db()
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    logger.info("Бот запущен (long-polling). Жду сообщений…")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот остановлен.")
