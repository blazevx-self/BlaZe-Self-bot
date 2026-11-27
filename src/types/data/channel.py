from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class ChannelData:
    id: int
    chat_id: int
    owner_telegram_id: int
    title: str
    username: str | None = None
    is_active: bool = True