from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert

from src.database.models.channel import ChannelOrm
from src.database.repositories.base import Base
from src.database.mappers.channel import orm_to_channel

from src.types.data.channel import ChannelData
from src.utils.logger import database_logger

class ChannelRepository(Base):
    async def upsert(
        self,
        chat_id: int,
        owner_telegram_id: int,
        title: str,
        username: str | None = None,
    ) -> ChannelData:
        database_logger.debug(f"[DB] Upsert channel | chat_id={chat_id} | owner={owner_telegram_id}")

        stmt = (
            insert(ChannelOrm)
            .values(
                chat_id=chat_id,
                owner_telegram_id=owner_telegram_id,
                title=title,
                username=username,
                is_active=True,
            )
            .on_conflict_do_update(
                index_elements=[ChannelOrm.chat_id],
                set_={
                    "title": title,
                    "username": username,
                    "is_active": True,
                }
            )
            .returning(ChannelOrm)
        )

        channel = await self.session.scalar(stmt)
        return orm_to_channel(channel)

    async def get_by_owner(self, owner_telegram_id: int) -> ChannelData | None:
        stmt = select(ChannelOrm).where(ChannelOrm.owner_telegram_id == owner_telegram_id)
        channel = await self.session.scalar(stmt)

        if channel is None:
            return None

        return orm_to_channel(channel)
    
    async def get_chat_by_id(self, chat_id: int) -> ChannelData | None:
        stmt = select(ChannelOrm).where(ChannelOrm.chat_id == chat_id)
        channel = await self.session.scalar(stmt)
        
        if channel is None:
            return None
        
        return orm_to_channel(channel)
    
    async def deactivate(self, chat_id: int) -> None:
        database_logger.debug(f"[DB] Deactivate channel | chat_id={chat_id}")
        
        stmt = (
            update(ChannelOrm)
            .where(ChannelOrm.chat_id == chat_id)
            .values(is_active=False)
        )
        await self.session.execute(stmt)

    async def rebind(
        self,
        owner_telegram_id: int,
        chat_id: int,
        title: str,
        username: str | None = None,
    ) -> ChannelData:
        stmt = (
            update(ChannelOrm)
            .where(ChannelOrm.owner_telegram_id == owner_telegram_id)
            .values(
                chat_id=chat_id,
                title=title,
                username=username,
                is_active=True
            )
            .returning(ChannelOrm)
        )

        channel = await self.session.scalar(stmt)
        return orm_to_channel(channel)