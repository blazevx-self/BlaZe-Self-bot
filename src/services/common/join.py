import aiogram.exceptions

from aiogram import Bot
from aiogram.types import ChatJoinRequest

from src.configs.yaml_loader import cfg
from src.core.enums.status import ResultStatus

from src.types.start_result import StartResult
from src.database.repositories.channel import ChannelRepository

class JoinService:
    def __init__(self, channel_repo: ChannelRepository):
        self.channel_repo = channel_repo
        self._names: dict[tuple[int, int], str] = {}

    @staticmethod
    def _who(user) -> str:
        if user.username:
            return f"@{user.username}"
        return user.full_name

    async def notify(self, event: ChatJoinRequest) -> StartResult | None:
        channel = await self.channel_repo.get_chat_by_id(event.chat.id)

        if channel is None or not channel.is_active:
            return None

        key = (event.chat.id, event.from_user.id)

        if key in self._names:
            return None

        who = self._who(event.from_user)
        self._names[key] = who

        title = event.chat.title or channel.title

        return StartResult(
            status=ResultStatus.NEED_CONNECT,
            text=cfg["message"]["join"]["incoming"].format(
                title=title,
                who=who
            )
        )

    async def decide(self, bot: Bot, chat_id: int, user_id: int, accept: bool) -> StartResult:
        texts = cfg["message"]["join"]
        who = self._names.pop((chat_id, user_id), "пользователь")

        try:
            if accept:
                await bot.approve_chat_join_request(chat_id, user_id)
            else:
                await bot.decline_chat_join_request(chat_id, user_id)
        except aiogram.exceptions.TelegramAPIError:
            return StartResult(status=ResultStatus.STALE, text=texts["stale"])

        key = "accepted" if accept else "declined"

        return StartResult(
            status=ResultStatus.SUCCESS,
            text=texts[key].format(who=who)
        )
