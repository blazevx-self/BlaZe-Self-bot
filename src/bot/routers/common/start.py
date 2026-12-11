import asyncio

from aiogram import Router, Bot, F
from aiogram.filters import CommandStart
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from dependency_injector.wiring import inject, Provide

from src.containers import Container
from src.configs.yaml_loader import cfg

from src.core.enums.status import ResultStatus
from src.core.constants.post import POST_MAX_LENGTH

from src.types.data.user import UserData

from src.services.common.start import StartService
from src.services.common.post import PostService

from src.bot.keyboards.start import connect_keyboard, back_keyboard
from src.bot.states import PostStates

from src.bot.utils.markup import menu_markup
from src.bot.utils.show_menu import show_menu

router = Router()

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
        reply_markup=menu_markup(result.status, me.username)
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
        reply_markup=menu_markup(result.status, me.username)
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

@router.callback_query(F.data == "last:delete")
@inject
async def last_delete(
        callback: CallbackQuery,
        user: UserData,
        bot: Bot,
        start_service: StartService = Provide[Container.start_service],
        post_service: PostService = Provide[Container.post_service]
):
    if callback.message is None:
        return

    row = post_service.get_last(user.telegram_id)

    if row is None:
        await callback.answer(
            cfg["message"]["start"]["last_fail"],
            show_alert=True
        )
        return

    try:
        await bot.delete_message(row["chat_id"], row["message_id"])
    except (TelegramForbiddenError, TelegramBadRequest):
        post_service.forget(user.telegram_id)

        await callback.answer(
            cfg["message"]["start"]["last_fail"],
            show_alert=True
        )
        return

    post_service.forget(user.telegram_id)

    await callback.answer(
        cfg["message"]["start"]["last_deleted"],
        show_alert=False
    )

    await show_menu(callback, user, bot, start_service)

@router.callback_query(F.data == "last:pin")
@inject
async def last_pin(
    callback: CallbackQuery,
    user: UserData,
    bot: Bot,
    post_service: PostService = Provide[Container.post_service]
):
    if post_service.get_last(user.telegram_id) is None:
        await callback.answer(
            cfg["message"]["start"]["last_empty"],
            show_alert=True
        )
        return

    try:
        ok = await post_service.pin_last(bot, user.telegram_id)
    except (TelegramForbiddenError, TelegramBadRequest):
        await callback.answer(
            cfg["message"]["start"]["last_fail"],
            show_alert=True
        )
        return

    if not ok:
        await callback.answer(
            cfg["message"]["start"]["last_empty"],
            show_alert=True
        )
        return

    await callback.answer(
        cfg["message"]["start"]["last_pinned"],
        show_alert=False
    )

@router.callback_query(F.data == "last:edit")
@inject
async def last_edit(
    callback: CallbackQuery,
    user: UserData,
    state: FSMContext,
    post_service: PostService = Provide[Container.post_service]
):
    if callback.message is None:
        return

    row = post_service.get_last(user.telegram_id)

    if row is None:
        await callback.answer(
            cfg["message"]["start"]["last_empty"],
            show_alert=True,
        )
        return

    if row["kind"] in ("poll", "video_note"):
        await callback.answer(
            cfg["message"]["start"]["last_cant_edit"],
            show_alert=True
        )
        return

    await state.set_state(PostStates.waiting_last_edit)
    await callback.answer()

    await callback.message.edit_text(
        cfg["message"]["start"]["last_ask_edit"],
        reply_markup=back_keyboard(),
        parse_mode="HTML"
    )

@router.message(PostStates.waiting_last_edit, F.text)
@inject
async def last_got_edit(
    message: Message,
    user: UserData,
    bot: Bot,
    state: FSMContext,
    post_service: PostService = Provide[Container.post_service],
    start_service: StartService = Provide[Container.start_service]
):
    html = message.html_text or message.text or ""

    if len(message.text or "") > POST_MAX_LENGTH:
        await message.answer(cfg["message"]["post"]["too_long"])
        return

    ok = await post_service.edit_last(bot, user.telegram_id, html)
    await state.clear()

    if not ok:
        await message.answer(cfg["message"]["start"]["last_cant_edit"])
        return

    try:
        await message.delete()
    except TelegramBadRequest:
        pass

    warn = await message.answer(cfg["message"]["start"]["last_edited"])
    await asyncio.sleep(3)

    try:
        await warn.delete()
    except TelegramBadRequest:
        pass

    result = await start_service.start(user, bot)
    me = await bot.get_me()

    await message.answer(
        result.text,
        reply_markup=menu_markup(result.status, me.username)
    )