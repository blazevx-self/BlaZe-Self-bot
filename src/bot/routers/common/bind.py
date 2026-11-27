import aiogram.exceptions

from aiogram import Router, Bot, F
from aiogram.enums import ChatType
from aiogram.types import ChatMemberUpdated, CallbackQuery

from dependency_injector.wiring import inject, Provide

from src.containers import Container
from src.core.enums.status import ResultStatus

from src.types.data.user import UserData

from src.services.common.bind import BindService
from src.services.common.start import StartService

from src.bot.keyboards.start import menu_keyboard, connect_keyboard

router = Router()

@router.my_chat_member(F.chat.type == ChatType.CHANNEL)
@inject
async def on_my_chat_member(
    event: ChatMemberUpdated,
    bot: Bot,
    bind_service: BindService = Provide[Container.bind_service],
    start_service: StartService = Provide[Container.start_service]
):
    result = await bind_service.handle(event, bot)

    if result is None:
        return

    actor_id = event.from_user.id
    markup = menu_keyboard() if result.status == ResultStatus.SUCCESS else None
    screen = start_service.pop_screen(actor_id)

    if screen is not None and result.status == ResultStatus.SUCCESS:
        chat_id, message_id = screen

        try:
            await bot.edit_message_text(
                result.text,
                chat_id=chat_id,
                message_id=message_id,
                reply_markup=markup
            )
        except aiogram.exceptions.TelegramAPIError:
            pass

    try:
        sent = await bot.send_message(actor_id, result.text, reply_markup=markup)

        if result.status == ResultStatus.SUCCESS:
            start_service.remember_screen(actor_id, sent.chat.id, sent.message_id)
    except aiogram.exceptions.TelegramAPIError:
        pass

@router.callback_query(F.data == "menu:unbind")
@inject
async def unbind_channel(
    callback: CallbackQuery,
    bot: Bot,
    user: UserData,
    bind_service: BindService = Provide[Container.bind_service],
    start_service: StartService = Provide[Container.start_service]
):
    if callback.message is None:
        return

    result = await bind_service.unbind(user.telegram_id, bot)
    me = await bot.get_me()

    await callback.answer("✅ Канал отвязан", show_alert=False)
    await callback.message.edit_text(
        result.text,
        reply_markup=connect_keyboard(me.username or "")
    )

    start_service.remember_screen(
        user.telegram_id,
        callback.message.chat.id,
        callback.message.message_id
    )