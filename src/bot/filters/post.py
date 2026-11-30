from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery

class PostPublishFilter(BaseFilter):
    async def __call__(self, event: CallbackQuery) -> bool:
        return event.data in {"post:publish", "post:publish:silent"}