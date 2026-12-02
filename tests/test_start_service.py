from unittest.mock import MagicMock

from src.core.enums.status import ResultStatus
from src.types.data.user import UserData
from src.types.data.channel import ChannelData

from src.services.common.start import StartService

class FakeChannelRepo:
    def __init__(self, channel=None):
        self.channel = channel

    async def get_by_owner(self, owner_id: int):
        return self.channel

class FakeBot:
    @staticmethod
    async def get_chat_member_count(chat_id):
        return 10

    @staticmethod
    async def get_chat(chat_id):
        chat = MagicMock()
        chat.description = ""
        chat.pending_join_request_count = 0
        return chat

def _user() -> UserData:
    return UserData(id=1, telegram_id=1, name="BlaZe")

def _channel(*, is_active: bool) -> ChannelData:
    return ChannelData(
        id=1,
        chat_id=-100123,
        owner_telegram_id=1,
        title="Мой канал",
        username="mych",
        is_active=is_active
    )

async def test_start_asks_to_connect_if_no_channel():
    service = StartService(FakeChannelRepo(None))
    result = await service.start(_user(), FakeBot())
    assert result.status == ResultStatus.NEED_CONNECT

async def test_start_asks_to_connect_if_channel_inactive():
    service = StartService(FakeChannelRepo(_channel(is_active=False)))
    result = await service.start(_user(), FakeBot())
    assert result.status == ResultStatus.NEED_CONNECT

async def test_start_shows_channel_link_if_active():
    service = StartService(FakeChannelRepo(_channel(is_active=True)))
    result = await service.start(_user(), FakeBot())
    assert result.status == ResultStatus.SUCCESS
    assert "t.me/mych" in result.text