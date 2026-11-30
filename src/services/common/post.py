from aiogram import Bot

from src.database.repositories.channel import ChannelRepository
from src.types.data.channel import ChannelData

class PostService:
    def __init__(self, channel_repo: ChannelRepository):
        self.channel_repo = channel_repo

    async def require_channel(self, owner_id: int) -> ChannelData | None:
        channel = await self.channel_repo.get_by_owner(owner_id)

        if channel is None:
            return None

        return channel

    @staticmethod
    async def publish(
        bot: Bot,
        chat_id: int,
        text: str,
        kind: str | None = None,
        file_id: str | None = None
    ) -> None:
        caption = text or None

        if kind == "photo" and file_id:
            await bot.send_photo(chat_id, file_id, caption=caption, parse_mode="HTML")
            return

        if kind == "video" and file_id:
            await bot.send_video(chat_id, file_id, caption=caption, parse_mode="HTML")
            return

        if kind == "document" and file_id:
            await bot.send_document(chat_id, file_id, caption=caption, parse_mode="HTML")
            return

        if kind == "audio" and file_id:
            await bot.send_audio(chat_id, file_id, caption=caption, parse_mode="HTML")
            return

        if kind == "voice" and file_id:
            await bot.send_voice(chat_id, file_id, caption=caption, parse_mode="HTML")
            return

        if kind == "video_note" and file_id:
            await bot.send_video_note(chat_id, file_id)
            return

        await bot.send_message(chat_id, text, parse_mode="HTML")