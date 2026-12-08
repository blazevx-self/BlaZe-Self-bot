import aiogram.exceptions
from aiogram import Bot

from src.configs.yaml_loader import cfg
from src.core.enums.status import ResultStatus

from src.types.data.user import UserData
from src.types.start_result import StartResult

from src.database.repositories.channel import ChannelRepository

from src.utils.channel_link import channel_title_link
from src.utils.plural import subscribers_word

class StartService:
    def __init__(self, channel_repo: ChannelRepository):
        self.channel_repo = channel_repo
        self._screens: dict[int, tuple[int, int]] = {}

    def remember_screen(self, user_id: int, chat_id: int, message_id: int) -> None:
        self._screens[user_id] = (chat_id, message_id)

    def pop_screen(self, user_id: int) -> tuple[int, int] | None:
        return self._screens.pop(user_id, None)

    async def start(self, user: UserData, bot: Bot) -> StartResult:
        texts = cfg["message"]["start"]
        channel = await self.channel_repo.get_by_owner(user.telegram_id)

        if channel is None or not channel.is_active:
            return StartResult(
                status=ResultStatus.NEED_CONNECT,
                text=texts["disconnected"]
            )

        try:
            members = await bot.get_chat_member_count(channel.chat_id)
            chat = await bot.get_chat(channel.chat_id)
        except aiogram.exceptions.TelegramForbiddenError:
            await self.channel_repo.deactivate(channel.chat_id)
            return StartResult(
                status=ResultStatus.NEED_CONNECT,
                text=texts["disconnected"]
            )
        except aiogram.exceptions.TelegramBadRequest as e:
            if "chat not found" not in str(e).lower():
                raise

            await self.channel_repo.deactivate(channel.chat_id)

            return StartResult(
                status=ResultStatus.NEED_CONNECT,
                text=texts["disconnected"]
            )

        description = ""
        pending = 0

        if chat is not None:
            description = chat.description or ""
            pending = getattr(chat, "pending_join_request_count", None) or 0

        text = texts["connected"].format(
            title=channel_title_link(
                channel.title,
                channel.username,
                channel.chat_id,
            ),
            members=members,
            subscribers=subscribers_word(members),
            description=description or "—",
            pending=pending
        )

        return StartResult(
            status=ResultStatus.SUCCESS,
            text=text
        )

    async def invite(self, user: UserData, bot: Bot) -> StartResult:
        texts = cfg["message"]["start"]
        channel = await self.channel_repo.get_by_owner(user.telegram_id)

        if channel is None or not channel.is_active:
            return StartResult(
                status=ResultStatus.NEED_CONNECT,
                text=texts["disconnected"]
            )

        try:
            link = await bot.export_chat_invite_link(channel.chat_id)
        except aiogram.exceptions.TelegramAPIError:
            return StartResult(
                status=ResultStatus.SUCCESS,
                text=texts["invite_fail"]
            )

        return StartResult(
            status=ResultStatus.SUCCESS,
            text=texts["invite"].format(link=link)
        )