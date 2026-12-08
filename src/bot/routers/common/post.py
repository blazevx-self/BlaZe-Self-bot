from aiogram import Router, F, Bot
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

from dependency_injector.wiring import inject, Provide

from src.containers import Container
from src.configs.yaml_loader import cfg

from src.core.enums.status import ResultStatus
from src.types.data.user import UserData

from src.services.common.post import PostService
from src.services.common.start import StartService

from src.bot.states import PostStates
from src.bot.filters.post import PostPublishFilter
from src.bot.keyboards.post import (
    post_ask_keyboard,
    post_preview_keyboard,
    post_url_ask_keyboard,
    post_link_keyboard
)
from src.bot.keyboards.start import connect_keyboard, menu_keyboard
from src.bot.routers.common.post_helpers import (
    _from_message,
    _show_preview,
    _delete_prompt,
    _delete_content,
    _outdated,
    _reject_album
)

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
    if await _outdated(callback, state):
        return

    await state.clear()

    result = await start_service.start(user, bot)
    me = await bot.get_me()

    await callback.answer()

    text = result.text
    markup = _menu_markup(result.status, me.username)

    try:
        await callback.message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest:
        await callback.message.delete()
        await callback.message.answer(text, reply_markup=markup)

@router.message(
    PostStates.waiting_text,
    F.text | F.video | F.photo | F.document
    | F.poll | F.audio | F.voice | F.video_note
)
async def post_got_text(message: Message, state: FSMContext):
    if message.media_group_id:
        await _reject_album(message, state)
        return

    kind, file_id, plain, html, limit = _from_message(message)

    if len(plain) > limit:
        await message.answer(cfg["message"]["post"]["too_long"])
        return

    data = await state.get_data()

    await _delete_prompt(message.bot, data)
    await state.set_state(PostStates.waiting_url)

    poll = message.poll

    await state.update_data(
        text=html,
        kind=kind,
        file_id=file_id,
        url=None,
        content_chat=message.chat.id,
        content_id=message.message_id,
        poll_question=poll.question if poll else None,
        poll_options=[o.text for o in poll.options] if poll else None,
        poll_type=poll.type if poll else None,
        poll_multiple=poll.allows_multiple_answers if poll else None,
        poll_correct=poll.correct_option_id if poll else None
    )

    sent = await message.answer(
        cfg["message"]["post"]["ask_url"],
        reply_markup=post_url_ask_keyboard()
    )

    await state.update_data(prompt_chat=sent.chat.id, prompt_id=sent.message_id)

@router.message(PostStates.waiting_url, F.text)
async def post_got_url(message: Message, state: FSMContext):
    url = (message.text or "").strip()

    if not url.startswith(("http://", "https://")):
        await message.answer(cfg["message"]["post"]["bad_url"])
        return

    data = await state.get_data()
    await _delete_prompt(message.bot, data)

    await state.update_data(url=url)
    await state.set_state(PostStates.confirm)

    await _show_preview(message, state)

    try:
        await message.delete()
    except TelegramBadRequest:
        pass

@router.callback_query(F.data == "post:skip_url", PostStates.waiting_url)
async def skip_url(callback: CallbackQuery, state: FSMContext):
    if await _outdated(callback, state):
        return

    await callback.answer()
    await state.update_data(url=None)
    await state.set_state(PostStates.confirm)

    data = await state.get_data()
    kind = data.get("kind")
    html = data.get("text") or ""

    if kind is None:
        await callback.message.edit_text(
            cfg["message"]["post"]["preview"].format(text=html),
            reply_markup=post_preview_keyboard(),
            parse_mode="HTML"
        )
        await _delete_content(callback.bot, data)
        return

    try:
        await callback.message.delete()
    except TelegramBadRequest:
        pass

    await _show_preview(callback.message, state)

@router.callback_query(F.data == "post:edit", PostStates.confirm)
async def post_edit(callback: CallbackQuery, state: FSMContext):
    if await _outdated(callback, state):
        return

    await state.set_state(PostStates.waiting_text)
    await callback.answer()

    text = cfg["message"]["post"]["ask_edit"]
    markup = post_ask_keyboard()

    try:
        await callback.message.edit_text(text, reply_markup=markup)
        sent = callback.message
    except TelegramBadRequest:
        await callback.message.delete()
        sent = await callback.message.answer(text, reply_markup=markup)

    await state.update_data(
        prompt_chat=sent.chat.id,
        prompt_id=sent.message_id,
        url=None
    )

@router.callback_query(PostPublishFilter(), PostStates.confirm)
@inject
async def post_publish(
    callback: CallbackQuery,
    user: UserData,
    bot: Bot,
    state: FSMContext,
    post_service: PostService = Provide[Container.post_service],
    start_service: StartService = Provide[Container.start_service]
):
    if await _outdated(callback, state):
        return

    data = await state.get_data()
    text = data.get("text") or ""
    kind = data.get("kind")
    file_id = data.get("file_id")
    url = data.get("url")
    silent = callback.data == "post:publish:silent"
    markup = post_link_keyboard(url) if url else None

    if kind is None and not text:
        await callback.answer()
        return

    async def _gone() -> None:
        await callback.answer(
            cfg["message"]["post"]["channel_gone"],
            show_alert=True
        )

        await state.clear()

        result = await start_service.start(user, bot)
        me = await bot.get_me()

        try:
            await callback.message.delete()
        except TelegramBadRequest:
            pass

        await callback.message.answer(
            result.text,
            reply_markup=_menu_markup(result.status, me.username)
        )

    channel = await post_service.require_channel(user.telegram_id)

    if channel is None:
        await _gone()
        return

    try:
        if kind == "poll":
            poll = callback.message.poll
            await bot.send_poll(
                chat_id=channel.chat_id,
                question=poll.question,
                options=[option.text for option in poll.options],
                is_anonymous=True,
                type=poll.type,
                allows_multiple_answers=poll.allows_multiple_answers,
                correct_option_id=poll.correct_option_id,
                disable_notification=silent,
                reply_markup=markup
            )
        else:
            await post_service.publish(
                bot,
                channel.chat_id,
                text,
                kind=kind,
                file_id=file_id,
                disable_notification=silent,
                reply_markup=markup
            )
    except TelegramForbiddenError:
        await _gone()
        return
    except TelegramBadRequest as e:
        if "chat not found" not in str(e).lower():
            raise

        await _gone()
        return

    await state.clear()
    await callback.answer(cfg["message"]["post"]["published"], show_alert=False)

    result = await start_service.start(user, bot)
    me = await bot.get_me()
    menu_text = result.text
    menu_markup = _menu_markup(result.status, me.username)

    try:
        await callback.message.edit_text(menu_text, reply_markup=menu_markup)
    except TelegramBadRequest:
        await callback.message.delete()
        await callback.message.answer(menu_text, reply_markup=menu_markup)

@router.callback_query(F.data.startswith("post:"))
async def post_outdated(callback: CallbackQuery):
    await callback.answer("ℹ️ Это сообщение уже неактуально", show_alert=True)