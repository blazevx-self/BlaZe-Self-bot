import asyncio

from aiogram import Bot
from aiogram.types import Message, CallbackQuery
from aiogram.utils.text_decorations import html_decoration
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext

from src.configs.yaml_loader import cfg
from src.core.constants.post import POST_MAX_LENGTH, POST_CAPTION_MAX_LENGTH

from src.bot.keyboards.post import post_preview_keyboard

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

async def _outdated(callback: CallbackQuery, state: FSMContext) -> bool:
    if callback.message is None:
        return True

    data = await state.get_data()

    if callback.message.message_id == data.get("prompt_id"):
        return False

    await callback.answer("ℹ️ Это сообщение уже неактуально.", show_alert=True)
    return True

async def _delete_prompt(bot: Bot, data: dict) -> None:
    prompt_chat = data.get("prompt_chat")
    prompt_id = data.get("prompt_id")

    if prompt_chat and prompt_id:
        try:
            await bot.delete_message(prompt_chat, prompt_id)
        except TelegramBadRequest:
            pass

async def _delete_content(bot: Bot, data: dict) -> None:
    chat_id = data.get("content_chat")
    content_id = data.get("content_id")

    if chat_id and content_id:
        try:
            await bot.delete_message(chat_id, content_id)
        except TelegramBadRequest:
            pass

async def _show_preview(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    kind = data.get("kind")
    html = data.get("text") or ""

    if kind is None:
        sent = await message.answer(
            cfg["message"]["post"]["preview"].format(text=html),
            reply_markup=post_preview_keyboard(),
            parse_mode="HTML"
        )

        await state.update_data(
            prompt_chat=sent.chat.id,
            prompt_id=sent.message_id
        )

        await _delete_content(message.bot, data)
        return

    if kind == "poll":
        question = data.get("poll_question")
        options = data.get("poll_options")

        if question and options:
            sent = await message.bot.send_poll(
                chat_id=message.chat.id,
                question=question,
                options=options,
                is_anonymous=True,
                type=data.get("poll_type") or "regular",
                allows_multiple_answers=bool(data.get("poll_allows_multiple")),
                correct_option_ids=data.get("poll_correct"),
                reply_markup=post_preview_keyboard()
            )

            await state.update_data(
                prompt_chat=message.chat.id,
                prompt_id=sent.message_id
            )

        await _delete_content(message.bot, data)
        return

    content_chat = data.get("content_chat")
    content_id = data.get("content_id")

    if content_chat and content_id:
        sent = await message.bot.copy_message(
            chat_id=message.chat.id,
            from_chat_id=content_chat,
            message_id=content_id,
            reply_markup=post_preview_keyboard()
        )
        await state.update_data(
            prompt_chat=message.chat.id,
            prompt_id=sent.message_id
        )
        await _delete_content(message.bot, data)

async def _reject_album(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    gid = message.media_group_id

    try:
        await message.delete()
    except TelegramBadRequest:
        pass

    if data.get("album") == gid:
        return

    await state.update_data(album=gid)
    warn = await message.answer(cfg["message"]["post"]["no_album"])
    await asyncio.sleep(3)

    try:
        await warn.delete()
    except TelegramBadRequest:
        pass