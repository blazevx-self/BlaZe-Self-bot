from unittest.mock import MagicMock

import aiogram.exceptions
from aiogram.types import ChatJoinRequest

from src.core.enums.status import ResultStatus
from src.types.data.channel import ChannelData

from src.services.common.join import JoinService

CHAT_ID = -1001
USER_ID = 5

class FakeChannelRepo:
    def __init__(self, channel=None):
        self.channel = channel

    async def get_chat_by_id(self,chat_id: int):
        return self.channel

class FakeBot:
    def __init__(self, *, fail=False):
        self.fail = fail
        self.approved = []
        self.declined = []

    async def approve_chat_join_request(self, chat_id, user_id):
        if self.fail:
            raise aiogram.exceptions.TelegramAPIError("approve", "gone")

        self.approved.append((chat_id, user_id))

    async def decline_chat_join_request(self, chat_id, user_id):
        if self.fail:
            raise aiogram.exceptions.TelegramAPIError("decline", "gone")

        self.declined.append((chat_id, user_id))

def _channel(*, is_active=True):
    return ChannelData(
        id=1,
        chat_id=CHAT_ID,
        owner_telegram_id=1,
        title="Мой канал",
        username="mych",
        is_active=is_active,
    )

def _event(*, username="ivan", full_name="Иван"):
    event = MagicMock()
    event.chat.id = CHAT_ID
    event.chat.title = "Мой канал"
    event.from_user.id = USER_ID
    event.from_user.username = username
    event.from_user.full_name = full_name
    return event

async def test_notify_silent_if_no_channel():
    service = JoinService(FakeChannelRepo(None))
    assert await service.notify(_event()) is None

async def test_notify_silent_if_inactive():
    service = JoinService(FakeChannelRepo(_channel(is_active=False)))
    assert await service.notify(_event()) is None

async def test_notify_once_then_skip():
    service = JoinService(FakeChannelRepo(_channel()))

    first = await service.notify(_event())
    second = await service.notify(_event())

    assert first is not None
    assert "@ivan" in first.text
    assert second is None

async def test_decide_accept():
    service = JoinService(FakeChannelRepo(_channel()))

    await service.notify(_event())

    bot = FakeBot()
    result = await service.decide(bot, CHAT_ID, USER_ID, accept=True)

    assert result.status == ResultStatus.SUCCESS
    assert bot.approved == [(CHAT_ID, USER_ID)]
    assert "@ivan" in result.text

async def test_decide_decline():
    service = JoinService(FakeChannelRepo(_channel()))
    await service.notify(_event())
    bot = FakeBot()
    result = await service.decide(bot, CHAT_ID, USER_ID, accept=False)
    assert result.status == ResultStatus.SUCCESS
    assert bot.declined == [(CHAT_ID, USER_ID)]

async def test_decline_stale():
    service = JoinService(FakeChannelRepo(_channel()))
    bot = FakeBot(fail=True)
    result = await service.decide(bot, CHAT_ID, USER_ID, accept=True)
    assert result.status == ResultStatus.STALE