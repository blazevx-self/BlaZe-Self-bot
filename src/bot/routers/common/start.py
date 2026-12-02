from aiogram import Router, Bot, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery

from dependency_injector.wiring import inject, Provide

from src.containers import Container

from src.core.enums.status import ResultStatus
from src.types.data.user import UserData

from src.services.common.start import StartService
from src.bot.keyboards.start import (
    connect_keyboard,
    menu_keyboard,
    back_keyboard
)

router = Router()

def _markup(status: ResultStatus, username: str | None):
    if status == ResultStatus.NEED_CONNECT:
        return connect_keyboard(username or "")
    return menu_keyboard()

@router.message(CommandStart())
@inject
async def start_cmd(
    message: Message,
    user: UserData,
    bot: Bot,
    start_service: StartService = Provide[Container.start_service]
):
    result = await start_service.start(user, bot)
    me = await bot.get_me()

    sent = await message.answer(
        result.text,
        reply_markup=_markup(result.status, me.username)
    )

    start_service.remember_screen(user.telegram_id, sent.chat.id, sent.message_id)

@router.callback_query(F.data == "menu:back")
@inject
async def back_to_menu(
    callback: CallbackQuery,
    user: UserData,
    bot: Bot,
    start_service: StartService = Provide[Container.start_service],
):
    result = await start_service.start(user, bot)
    me = await bot.get_me()

    await callback.answer()

    await callback.message.edit_text(
        result.text,
        reply_markup=_markup(result.status, me.username)
    )

    start_service.remember_screen(
        user.telegram_id,
        callback.message.chat.id,
        callback.message.message_id
    )

@router.callback_query(F.data == "menu:invite")
@inject
async def invite(
    callback: CallbackQuery,
    user: UserData,
    bot: Bot,
    start_service: StartService = Provide[Container.start_service],
):
    if callback.message is None:
        return

    result = await start_service.invite(user, bot)
    await callback.answer()

    if result.status == ResultStatus.NEED_CONNECT:
        me = await bot.get_me()
        await callback.message.edit_text(
            result.text,
            reply_markup=connect_keyboard(me.username or "")
        )
        return

    await callback.message.edit_text(
        result.text,
        reply_markup=back_keyboard()
    )

