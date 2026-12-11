from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery

from src.types.data.user import UserData
from src.services import StartService
from src.bot.utils.markup import menu_markup

async def show_menu(
    callback: CallbackQuery,
    user: UserData,
    bot: Bot,
    start_service: StartService,
) -> None:
    result = await start_service.start(user, bot)
    me = await bot.get_me()
    text = result.text
    markup = menu_markup(result.status, me.username)

    try:
        await callback.message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest:
        await callback.message.delete()
        await callback.message.answer(text, reply_markup=markup)