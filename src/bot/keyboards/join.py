from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from src.configs.yaml_loader import cfg

def join_keyboard(chat_id: int, user_id: int) -> InlineKeyboardMarkup:
    buttons = cfg["message"]["join"]["buttons"]
    builder = InlineKeyboardBuilder()

    builder.button(text=buttons["accept"], callback_data=f"j:ok:{chat_id}:{user_id}")
    builder.button(text=buttons["decline"], callback_data=f"j:no:{chat_id}:{user_id}")

    builder.adjust(2)
    return builder.as_markup()