from unittest.mock import MagicMock

from aiogram.enums import ChatMemberStatus, ChatType

from src.core.enums.status import ResultStatus
from src.types.data.channel import ChannelData

from src.services.common.bind import BindService

BOT_ID = 99
CHAT_ID = -1001
PROMOTED = dict(old=ChatMemberStatus.MEMBER, new=ChatMemberStatus.ADMINISTRATOR)

class FakeChannelRepo:
    def __init__(self, channel=None):
        self.channel = channel
        self.deactivated = []
        self.did_upsert = False
        self.did_rebind = False

    async def get_by_owner(self, owner_id: int):
        return self.channel

    async def deactivate(self, chat_id: int):
        self.deactivated.append(chat_id)

    async def upsert(self, chat_id, owner_id, title, username):
        self.did_upsert = True
        return ChannelData(
            id=1,
            chat_id=chat_id,
            owner_telegram_id=owner_id,
            title=title,
            username=username,
            is_active=True
        )

    async def rebind(self, owner_id, chat_id, title, username):
        self.did_rebind = True
        return ChannelData(
            id=1,
            chat_id=chat_id,
            owner_telegram_id=owner_id,
            title=title,
            username=username,
            is_active=True,
        )

class FakeBot:
    def __init__(self, *, bot_id=BOT_ID, is_creator=True):
        self.id = bot_id
        self.is_creator = is_creator
        self.left = []

    async def get_chat_member(self, chat_id, user_id):
        member = MagicMock()

        member.status = (
            ChatMemberStatus.CREATOR
            if self.is_creator
            else ChatMemberStatus.MEMBER
        )

        return member

    async def leave_chat(self, chat_id):
        self.left.append(chat_id)

    async def get_chat_member_count(self, chat_id):
        return 10

    async def get_chat(self, chat_id):
        chat = MagicMock()
        chat.description = ""
        chat.pending_join_request_count = 0
        return chat

def _event(
    *,
    new,
    old,
    chat_type=ChatType.CHANNEL,
    chat_id=CHAT_ID,
    actor_id=1
):
    event = MagicMock()

    event.chat.type = chat_type
    event.chat.id = chat_id
    event.chat.title = "Мой канал"
    event.chat.username = "mych"
    event.new_chat_member.user.id = BOT_ID
    event.old_chat_member.status = old
    event.new_chat_member.status = new
    event.from_user.id = actor_id

    return event

def _existing(*, chat_id, is_active):
    return ChannelData(
        id=1,
        chat_id=chat_id,
        owner_telegram_id=1,
        title="Старый",
        username="old",
        is_active=is_active,
    )

async def test_ignores_non_channel():
    result = await BindService(FakeChannelRepo()).handle(
        _event(**PROMOTED, chat_type=ChatType.SUPERGROUP),
        FakeBot()
    )
    assert result is None

async def test_deactivates_when_kicked():
    repo = FakeChannelRepo()

    result = await BindService(repo).handle(
        _event(
            old=ChatMemberStatus.ADMINISTRATOR,
            new=ChatMemberStatus.KICKED
        ),
        FakeBot()
    )

    assert result is None
    assert repo.deactivated == [CHAT_ID]

async def test_ignores_already_admin():
    repo = FakeChannelRepo()

    result = await BindService(repo).handle(
        _event(
            old=ChatMemberStatus.ADMINISTRATOR,
            new=ChatMemberStatus.ADMINISTRATOR
        ),
        FakeBot()
    )

    assert result is None
    assert repo.did_upsert is False

async def test_rejects_non_creator():
    repo = FakeChannelRepo()
    bot = FakeBot(is_creator=False)

    result = await BindService(repo).handle(
        _event(**PROMOTED),
        bot
    )

    assert result.status == ResultStatus.NOT_CREATOR
    assert bot.left == [CHAT_ID]

async def test_rejects_already_bound():
    repo = FakeChannelRepo(_existing(chat_id=-1002, is_active=True))
    bot = FakeBot()

    result = await BindService(repo).handle(_event(**PROMOTED), bot)

    assert result.status == ResultStatus.ALREADY_BOUND
    assert bot.left == [CHAT_ID]

async def test_binds_new_channel():
    repo = FakeChannelRepo()

    result = await BindService(repo).handle(
        _event(**PROMOTED),
        FakeBot()
    )

    assert result.status == ResultStatus.SUCCESS
    assert repo.did_upsert is True
    assert "t.me/mych" in result.text

async def test_rebinds_inactive_other_chat():
    repo = FakeChannelRepo(
        _existing(chat_id=-1002, is_active=False)
    )

    result = await BindService(repo).handle(
        _event(**PROMOTED),
        FakeBot()
    )

    assert result.status == ResultStatus.SUCCESS
    assert repo.did_rebind is True
    assert repo.did_upsert is False

async def test_unbind_deactivates_and_leaves():
    repo = FakeChannelRepo(_existing(chat_id=CHAT_ID, is_active=True))
    bot = FakeBot()

    result = await BindService(repo).unbind(1, bot)

    assert result.status == ResultStatus.NEED_CONNECT
    assert repo.deactivated == [CHAT_ID]
    assert bot.left == [CHAT_ID]