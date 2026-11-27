from aiogram import Router, Bot, F
from aiogram.types import ChatJoinRequest, CallbackQuery
from dependency_injector.wiring import inject, Provide

from src.containers import Container
from src.core.enums.status import ResultStatus

from src.database.repositories.channel import ChannelRepository
from src.services.common.join import JoinService

from src.bot.keyboards.join import join_keyboard

router = Router()

@router.chat_join_request()
@inject
async def on_join_request(
    event: ChatJoinRequest,
    bot: Bot,
    join_service: JoinService = Provide[Container.join_service],
    channel_repo: ChannelRepository = Provide[Container.channel_repo]
):
    result = await join_service.notify(event)

    if result is None:
        return None

    channel = await channel_repo.get_chat_by_id(event.chat.id)

    if channel is None:
        return None

    try:
        await bot.send_message(
            channel.owner_telegram_id,
            result.text,
            reply_markup=join_keyboard(event.chat.id, event.from_user.id)
        )
    except Exception:
        pass

@router.callback_query(F.data.startswith("j:"))
@inject
async def on_join_decide(
    callback: CallbackQuery,
    bot: Bot,
    join_service: JoinService = Provide[Container.join_service],
):
    _, action, chat_id_s, user_id_s = callback.data.split(":")
    chat_id, user_id = int(chat_id_s), int(user_id_s)

    result = await join_service.decide(bot, chat_id, user_id, accept=(action == "ok"))

    if result.status == ResultStatus.STALE:
        await callback.answer(result.text, show_alert=True)
        return

    await callback.answer()
    await callback.message.edit_text(result.text)