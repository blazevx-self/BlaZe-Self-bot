import time

from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, Message

from src.database.repositories.channel import ChannelRepository
from src.types.data.channel import ChannelData

class PostService:
    def __init__(self, channel_repo: ChannelRepository):
        self.channel_repo = channel_repo
        self._last: dict[int, dict] = {}

    async def require_channel(self, owner_id: int) -> ChannelData | None:
        channel = await self.channel_repo.get_by_owner(owner_id)

        if channel is None or not channel.is_active:
            return None

        return channel

    def remember(
        self,
        owner_id: int,
        chat_id: int,
        message_id: int,
        kind: str | None
    ) -> None:
        self._last[owner_id] = {
            "chat_id": chat_id,
            "message_id": message_id,
            "kind": kind,
            "at": time.time()
        }

    def get_last(self, owner_id: int) -> dict | None:
        row = self._last.get(owner_id)

        if row is None:
            return None

        if time.time() - row["at"] > 24 * 3600:
            self._last.pop(owner_id, None)
            return None

        return row

    def forget(self, owner_id: int) -> None:
        self._last.pop(owner_id, None)

    async def pin_last(self, bot: Bot, owner_id: int) -> bool:
        row = self.get_last(owner_id)

        if row is None:
            return False

        await bot.pin_chat_message(row["chat_id"], row["message_id"])
        return True

    async def edit_last(self, bot: Bot, owner_id: int, html: str) -> bool:
        row = self.get_last(owner_id)

        if row is None:
            return False

        if row["kind"] == "poll" or row["kind"] == "video_note":
            return False

        if row["kind"] is None:
            await bot.edit_message_text(
                text=html,
                chat_id=row["chat_id"],
                message_id=row["message_id"],
                parse_mode="HTML"
            )
        else:
            await bot.edit_message_caption(
                chat_id=row["chat_id"],
                message_id=row["message_id"],
                caption=html or None,
                parse_mode="HTML"
            )

        return True

    @staticmethod
    async def publish(
        bot: Bot,
        chat_id: int,
        text: str,
        kind: str | None = None,
        file_id: str | None = None,
        disable_notification: bool = False,
        reply_markup: InlineKeyboardMarkup | None = None,
    ) -> Message:
        caption = text or None
        extra = dict(
            disable_notification=disable_notification,
            reply_markup=reply_markup
        )

        if kind == "photo" and file_id:
            return await bot.send_photo(
                chat_id, file_id, caption=caption, parse_mode="HTML", **extra
            )
        if kind == "video" and file_id:
            return await bot.send_video(
                chat_id, file_id, caption=caption, parse_mode="HTML", **extra
            )
        if kind == "document" and file_id:
            return await bot.send_document(
                chat_id, file_id, caption=caption, parse_mode="HTML", **extra
            )
        if kind == "audio" and file_id:
            return await bot.send_audio(
                chat_id, file_id, caption=caption, parse_mode="HTML", **extra
            )
        if kind == "voice" and file_id:
            return await bot.send_voice(
                chat_id, file_id, caption=caption, parse_mode="HTML", **extra
            )
        if kind == "video_note" and file_id:
            return await bot.send_video_note(chat_id, file_id, **extra)

        return await bot.send_message(chat_id, text, parse_mode="HTML", **extra)