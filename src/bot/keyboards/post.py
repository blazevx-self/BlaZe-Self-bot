from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from src.configs.yaml_loader import cfg

def post_ask_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=cfg["message"]["post"]["buttons"]["cancel"], callback_data="post:cancel")
    return builder.as_markup()

def post_preview_keyboard() -> InlineKeyboardMarkup:
    buttons = cfg["message"]["post"]["buttons"]

    builder = InlineKeyboardBuilder()

    builder.button(text=buttons["publish"], callback_data="post:publish")
    builder.button(text=buttons["silent"], callback_data="post:publish:silent")
    builder.button(text=buttons["edit"], callback_data="post:edit")
    builder.button(text=buttons["cancel"], callback_data="post:cancel")

    builder.adjust(1, 1, 2)
    return builder.as_markup()

def post_link_keyboard(url: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text=cfg["message"]["post"]["buttons"]["open"],
        url=url
    )
    return builder.as_markup()

def post_url_ask_keyboard() -> InlineKeyboardMarkup:
    buttons = cfg["message"]["post"]["buttons"]
    builder = InlineKeyboardBuilder()

    builder.button(text=buttons["skip_url"], callback_data="post:skip_url")
    builder.button(text=buttons["cancel"], callback_data="post:cancel")

    builder.adjust(1)
    return builder.as_markup()