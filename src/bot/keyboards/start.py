from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from src.configs.yaml_loader import cfg

def connect_keyboard(username: str) -> InlineKeyboardMarkup:
    buttons = cfg["message"]["start"]["buttons"]
    builder = InlineKeyboardBuilder()

    builder.button(
        text=buttons["connect"],
        url=(
            f"https://t.me/{username}"
            f"?startchannel&admin=post_messages+delete_messages"
            f"+invite_users+edit_messages+pin_messages"
        )
    )
    builder.button(text=buttons["help"], callback_data="menu:help")

    builder.adjust(1)
    return builder.as_markup()

def menu_keyboard() -> InlineKeyboardMarkup:
    buttons = cfg["message"]["start"]["buttons"]
    builder = InlineKeyboardBuilder()

    builder.button(text=buttons["new_post"], callback_data="menu:new_post")
    builder.button(text=buttons["last_pin"], callback_data="last:pin")
    builder.button(text=buttons["last_edit"], callback_data="last:edit")
    builder.button(text=buttons["last_delete"], callback_data="last:delete")
    builder.button(text=buttons["invite"], callback_data="menu:invite")
    builder.button(text=buttons["unbind"], callback_data="menu:unbind")

    builder.adjust(1, 2, 1, 1, 1)
    return builder.as_markup()

def back_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(
        text=cfg["message"]["start"]["buttons"]["back"],
        callback_data="menu:back"
    )

    return builder.as_markup()