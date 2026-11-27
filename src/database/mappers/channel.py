from src.database.models.channel import ChannelOrm
from src.types.data.channel import ChannelData

def orm_to_channel(channel: ChannelOrm) -> ChannelData:
    return ChannelData(
        id=channel.id,
        chat_id=channel.chat_id,
        owner_telegram_id=channel.owner_telegram_id,
        title=channel.title,
        username=channel.username,
        is_active=channel.is_active
    )