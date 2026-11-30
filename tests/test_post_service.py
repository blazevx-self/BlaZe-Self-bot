from src.types.data.channel import ChannelData
from src.services.common.post import PostService

class FakeChannelRepo:
    def __init__(self, channel=None):
        self.channel = channel

    async def get_by_owner(self, owner_id):
        return self.channel

class FakeBot:
    def __init__(self):
        self.sent = []
        self.sent_photo = []

    async def send_message(self, chat_id, text, parse_mode=None, **kwargs):
        self.sent.append((chat_id, text, parse_mode))

    async def send_photo(self, chat_id, photo, caption=None, parse_mode=None, **kwargs):
        self.sent_photo.append((chat_id, photo, caption, parse_mode))

def _channel(*, is_active: bool) -> ChannelData:
    return ChannelData(
        id=1,
        chat_id=-100123,
        owner_telegram_id=1,
        title="Мой канал",
        username="mych",
        is_active=is_active
    )

async def test_require_channel_none():
    service = PostService(FakeChannelRepo(None))
    assert await service.require_channel(1) is None

async def test_require_channel_ok():
    channel = _channel(is_active=True)
    service = PostService(FakeChannelRepo(channel))
    got = await service.require_channel(1)
    assert got is not None
    assert got.chat_id == channel.chat_id

async def test_publish_sends_html():
    bot = FakeBot()
    await PostService.publish(bot, -1001, "<b>hi</b>")
    assert bot.sent == [(-1001, "<b>hi</b>", "HTML")]

async def test_publish_photo_with_caption():
    bot = FakeBot()
    await PostService.publish(
        bot, -1001, "<b>hi</b>", kind="photo", file_id="file-1"
    )
    assert bot.sent_photo == [(-1001, "file-1", "<b>hi</b>", "HTML")]