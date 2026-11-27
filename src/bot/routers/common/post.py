from html import escape

from aiogram import Router, F, Bot
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from dependency_injector.wiring import inject, Provide

from src.containers import Container
from src.configs.yaml_loader import cfg

from src.core.enums.status import ResultStatus
from src.core.constants.post import POST_MAX_LENGTH

from src.types.data.user import UserData

from src.services.common.post import PostService
from src.services.common.start import StartService

from src.bot.states import PostStates
from src.bot.keyboards.post import post_ask_keyboard, post_preview_keyboard
from src.bot.keyboards.start import connect_keyboard, menu_keyboard

router = Router()

def _menu_markup(status: ResultStatus, username: str | None):
    if status == ResultStatus.NEED_CONNECT:
        return connect_keyboard(username or "")
    return menu_keyboard()

@router.callback_query(F.data == "menu:new_post")
@inject
async def new_post(
    callback: CallbackQuery,
    user: UserData,
    state: FSMContext,
    post_service: PostService = Provide[Container.post_service]
):
    if callback.message is None:
        return

    channel = await post_service.require_channel(user.telegram_id)

    if channel is None:
        await callback.answer("ℹ️ Сначала подключи канал", show_alert=False)
        return

    await state.set_state(PostStates.waiting_text)
    await callback.answer()
    await callback.message.edit_text(
        cfg["message"]["post"]["ask"],
        reply_markup=post_ask_keyboard()
    )

    await state.update_data(
        prompt_chat=callback.message.chat.id,
        prompt_id=callback.message.message_id,
    )

@router.callback_query(F.data == "post:cancel")
@inject
async def post_cancel(
    callback: CallbackQuery,
    user: UserData,
    bot: Bot,
    state: FSMContext,
    start_service: StartService = Provide[Container.start_service]
):
    if callback.message is None:
        return

    await state.clear()

    result = await start_service.start(user)
    me = await bot.get_me()

    await callback.answer()
    await callback.message.edit_text(
        result.text,
        reply_markup=_menu_markup(result.status, me.username)
    )

@router.message(PostStates.waiting_text, F.text)
async def post_got_text(message: Message, state: FSMContext):
    text = message.text or ""

    if len(text) > POST_MAX_LENGTH:
        await message.answer(cfg["message"]["post"]["too_long"])
        return

    data = await state.get_data()
    prompt_chat = data.get("prompt_chat")
    prompt_id = data.get("prompt_id")

    if prompt_chat and prompt_id:
        try:
            await message.bot.delete_message(prompt_chat, prompt_id)
        except Exception:
            pass

    html = message.html_text or escape(text)

    await state.set_state(PostStates.confirm)
    await state.update_data(text=html)

    await message.answer(
        cfg["message"]["post"]["preview"].format(text=html),
        reply_markup=post_preview_keyboard(),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "post:edit", PostStates.confirm)
async def post_edit(callback: CallbackQuery, state: FSMContext):
    if callback.message is None:
        return

    await state.set_state(PostStates.waiting_text)

    await callback.answer()
    await callback.message.edit_text(
        cfg["message"]["post"]["ask_edit"],
        reply_markup=post_ask_keyboard()
    )

    await state.update_data(
        prompt_chat=callback.message.chat.id,
        prompt_id=callback.message.message_id
    )

@router.callback_query(F.data == "post:publish", PostStates.confirm)
@inject
async def post_publish(
    callback: CallbackQuery,
    user: UserData,
    bot: Bot,
    state: FSMContext,
    post_service: PostService = Provide[Container.post_service],
    start_service: StartService = Provide[Container.start_service]
):
    if callback.message is None:
        return

    data = await state.get_data()
    text = data.get("text") or ""

    if not text:
        await callback.answer(cfg["message"]["post"]["too_long"], show_alert=True)
        return

    channel = await post_service.require_channel(user.telegram_id)

    if channel is None:
        await callback.answer("ℹ️ Сначала подключи канал", show_alert=False)
        return

    await post_service.publish(bot, channel.chat_id, text)
    await state.clear()
    await callback.answer(cfg["message"]["post"]["published"], show_alert=False)

    result = await start_service.start(user)
    me = await bot.get_me()

    await callback.message.edit_text(
        result.text,
        reply_markup=_menu_markup(result.status, me.username)
    )