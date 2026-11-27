import time

from contextlib import suppress
from typing import Any, Awaitable, Callable, Dict
from cachetools import TTLCache

from aiogram import BaseMiddleware
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, Message, TelegramObject

from src.configs.yaml_loader import cfg
from src.utils.logger import system_logger

class CallbackSpamMiddleware(BaseMiddleware):
    def __init__(self, time_limit: float = 1.0) -> None:
        self.cache: TTLCache = TTLCache(maxsize=10_000, ttl=time_limit)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if not isinstance(event, CallbackQuery) or event.from_user is None:
            return await handler(event, data)

        user_id = event.from_user.id

        if user_id in self.cache:
            system_logger.warning(f"[SPAM] Click blocked | user_id={user_id}")

            with suppress(TelegramBadRequest):
                await event.answer(cfg["message"]["antispam"]["button"], show_alert=False)

            return None

        self.cache[user_id] = True
        return await handler(event, data)

class MessageFloodMiddleware(BaseMiddleware):
    def __init__(self, window_seconds: int = 5, max_messages: int = 8) -> None:
        self.cache: TTLCache = TTLCache(maxsize=10_000, ttl=window_seconds)
        self.window_seconds = window_seconds
        self.max_messages = max_messages

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message) or event.from_user is None:
            return await handler(event, data)

        if event.text and event.text.startswith("/"):
            return await handler(event, data)

        user_id = event.from_user.id
        now = time.monotonic()

        history = [t for t in self.cache.get(user_id, []) if now - t < self.window_seconds]
        history.append(now)

        self.cache[user_id] = history

        if len(history) > self.max_messages:
            system_logger.warning(
                f"[FLOOD] user_id={user_id} | requests={len(history)}"
            )

            if len(history) == self.max_messages + 1:
                await event.answer(cfg["message"]["antispam"]["flood"])

            return None

        return await handler(event, data)