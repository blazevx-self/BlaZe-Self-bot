from src.configs.yaml_loader import cfg
from src.core.enums.status import ResultStatus

from src.types.data.user import UserData
from src.types.start_result import StartResult

from src.database.repositories.channel import ChannelRepository
from src.utils.channel_link import channel_title_link

class StartService:
    def __init__(self, channel_repo: ChannelRepository):
        self.channel_repo = channel_repo
        self._screens: dict[int, tuple[int, int]] = {}

    def remember_screen(self, user_id: int, chat_id: int, message_id: int) -> None:
        self._screens[user_id] = (chat_id, message_id)

    def pop_screen(self, user_id: int) -> tuple[int, int] | None:
        return self._screens.pop(user_id, None)

    async def start(self, user: UserData) -> StartResult:
        texts = cfg["message"]["start"]
        channel = await self.channel_repo.get_by_owner(user.telegram_id)

        if channel is None or not channel.is_active:
            return StartResult(
                status=ResultStatus.NEED_CONNECT,
                text=texts["disconnected"]
            )

        return StartResult(
            status=ResultStatus.SUCCESS,
            text=texts["connected"].format(
                title=channel_title_link(
                    channel.title, channel.username, channel.chat_id
                )
            )
        )