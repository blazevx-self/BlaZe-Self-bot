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
    async def publish(bot: Bot, chat_id: int, text: str) -> None:
        await bot.send_message(chat_id, text, parse_mode="HTML")