from aiogram import Bot, Dispatcher

from app.bot.handlers import router
from app.core.config import settings


def create_dispatcher() -> tuple[Bot, Dispatcher]:
    bot = Bot(token=settings.telegram_bot_token)
    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    return bot, dispatcher