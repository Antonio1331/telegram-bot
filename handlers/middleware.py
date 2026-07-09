"""Middleware контроля доступа: whitelist (п.5.3 ТЗ) и блокировка пользователей."""
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from config import ADMIN_USER_IDS, ALLOWED_USER_IDS
from db.users import is_blocked


class AccessMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: TelegramObject, data):
        user = data.get("event_from_user")
        if user is not None:
            # 1. Whitelist (если задан) — игнорируем неразрешённых пользователей
            if ALLOWED_USER_IDS is not None and user.id not in ALLOWED_USER_IDS:
                return None
            # 2. Блокировка (администратора заблокировать нельзя)
            if user.id not in ADMIN_USER_IDS and await is_blocked(user.id):
                return None
        return await handler(event, data)
