from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup

from src.database.repositories.channel import ChannelRepository
from src.types.data.channel import ChannelData

class PostService:
    def __init__(self, channel_repo: ChannelRepository):
        self.channel_repo = channel_repo

    async def require_channel(self, owner_id: int) -> ChannelData | None:
        channel = await self.channel_repo.get_by_owner(owner_id)

        if channel is None or not channel.is_active:
            return None

        return channel

    @staticmethod
    async def publish(
        bot: Bot,
        chat_id: int,
        text: str,
        kind: str | None = None,
        file_id: str | None = None,
        disable_notification: bool = False,
        reply_markup: InlineKeyboardMarkup | None = None,
    ) -> None:
        caption = text or None
        extra = dict(
            disable_notification=disable_notification,
            reply_markup=reply_markup
        )

        if kind == "photo" and file_id:
            await bot.send_photo(chat_id, file_id, caption=caption, parse_mode="HTML", **extra)
            return

        if kind == "video" and file_id:
            await bot.send_video(chat_id, file_id, caption=caption, parse_mode="HTML", **extra)
            return

        if kind == "document" and file_id:
            await bot.send_document(chat_id, file_id, caption=caption, parse_mode="HTML", **extra)
            return

        if kind == "audio" and file_id:
            await bot.send_audio(chat_id, file_id, caption=caption, parse_mode="HTML", **extra)
            return

        if kind == "voice" and file_id:
            await bot.send_voice(chat_id, file_id, caption=caption, parse_mode="HTML", **extra)
            return

        if kind == "video_note" and file_id:
            await bot.send_video_note(chat_id, file_id, **extra)
            return

        await bot.send_message(chat_id, text, parse_mode="HTML", **extra)