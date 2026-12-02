from aiogram import Router, F, Bot
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from aiogram.utils.text_decorations import html_decoration
from aiogram.exceptions import TelegramBadRequest

from dependency_injector.wiring import inject, Provide

from src.containers import Container
from src.configs.yaml_loader import cfg

from src.core.enums.status import ResultStatus
from src.core.constants.post import POST_MAX_LENGTH, POST_CAPTION_MAX_LENGTH

from src.types.data.user import UserData

from src.services.common.post import PostService
from src.services.common.start import StartService

from src.bot.states import PostStates
from src.bot.filters.post import PostPublishFilter
from src.bot.keyboards.post import post_ask_keyboard, post_preview_keyboard
from src.bot.keyboards.start import connect_keyboard, menu_keyboard

router = Router()

def _menu_markup(status: ResultStatus, username: str | None):
    if status == ResultStatus.NEED_CONNECT:
        return connect_keyboard(username or "")
    return menu_keyboard()

def _html(plain: str, entities) -> str:
    if not plain:
        return ""
    return html_decoration.unparse(plain, entities)

def _from_message(message: Message):
    if message.poll:
        question = message.poll.question or ""
        return "poll", None, question, question, POST_MAX_LENGTH

    if message.video_note:
        return "video_note", message.video_note.file_id, "", "", POST_CAPTION_MAX_LENGTH

    if message.photo:
        kind, file_id = "photo", message.photo[-1].file_id

    elif message.video:
        kind, file_id = "video", message.video.file_id
    elif message.document:
        kind, file_id = "document", message.document.file_id
    elif message.audio:
        kind, file_id = "audio", message.audio.file_id
    elif message.voice:
        kind, file_id = "voice", message.voice.file_id

    else:
        plain = message.text or ""
        html = message.html_text or _html(plain, message.entities)
        return None, None, plain, html, POST_MAX_LENGTH

    plain = message.caption or ""
    html = _html(plain, message.caption_entities)

    return kind, file_id, plain, html, POST_CAPTION_MAX_LENGTH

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
    kind, file_id, plain, html, limit = _from_message(message)

    if len(plain) > limit:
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

    await state.set_state(PostStates.confirm)
    await state.update_data(text=html, kind=kind, file_id=file_id)

    if kind is None:
        await message.answer(
            cfg["message"]["post"]["preview"].format(text=html),
            reply_markup=post_preview_keyboard(),
            parse_mode="HTML"
        )
    else:
        await message.copy_to(
            chat_id=message.chat.id,
            reply_markup=post_preview_keyboard()
        )

    try:
        await message.delete()
    except TelegramBadRequest:
        pass

@router.callback_query(F.data == "post:edit", PostStates.confirm)
async def post_edit(callback: CallbackQuery, state: FSMContext):
    if callback.message is None:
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

    await state.update_data(prompt_chat=sent.chat.id, prompt_id=sent.message_id)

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
    if callback.message is None:
        return

    data = await state.get_data()
    text = data.get("text") or ""
    kind = data.get("kind")
    file_id = data.get("file_id")
    silent = callback.data == "post:publish:silent"

    if not text and not file_id:
        await callback.answer()
        return

    channel = await post_service.require_channel(user.telegram_id)

    if channel is None:
        await callback.answer("ℹ️ Сначала подключи канал", show_alert=False)
        return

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
            disable_notification=silent
        )
    else:
        await post_service.publish(
            bot,
            channel.chat_id,
            text,
            kind=kind,
            file_id=file_id,
            disable_notification=silent
        )

    await state.clear()
    await callback.answer(cfg["message"]["post"]["published"], show_alert=False)

    result = await start_service.start(user, bot)
    me = await bot.get_me()
    text = result.text
    markup = _menu_markup(result.status, me.username)

    try:
        await callback.message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest:
        await callback.message.delete()
        await callback.message.answer(text, reply_markup=markup)