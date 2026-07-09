"""Точка входа: запуск Telegram-бота «Женский Коуч: от хаоса к системе»."""
import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.telegram import TelegramAPIServer

from config import BOT_TOKEN, validate_config
from db.database import close_pool, init_pool
from handlers.admin import router as admin_router
from handlers.chat import router as chat_router
from handlers.commands import router as commands_router
from handlers.middleware import AccessMiddleware
from scheduler.jobs import setup_scheduler


async def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    validate_config()

    await init_pool()

    # Укажите здесь URL вашего развернутого проекта на Vercel.
    # Префикс /api на конце обязателен.
    MY_PRIVATE_SERVER = "https://proxy-nu-swart.vercel.app/api"

    # Инициализируем бота через персональное зеркало без лишних аргументов сессии
    bot = Bot(
        token=BOT_TOKEN,
        server=TelegramAPIServer.from_base(MY_PRIVATE_SERVER)
    )

    dp = Dispatcher()

    # Мидлвари временно отключены для изоляции теста
    # dp.message.middleware(AccessMiddleware())
    # dp.callback_query.middleware(AccessMiddleware())

    # Порядок роутеров: админ-команды, обычные команды, свободный диалог
    dp.include_router(admin_router)
    dp.include_router(commands_router)
    dp.include_router(chat_router)

    scheduler = setup_scheduler(bot)

    logging.getLogger(__name__).info("Бот запущен через персональное зеркало")
    try:
        await dp.start_polling(bot, skip_updates=True)
    finally:
        scheduler.shutdown(wait=False)
        await close_pool()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())