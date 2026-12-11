from contextvars import ContextVar

from aiogram import Bot
from sqlalchemy.ext.asyncio import AsyncSession

from dependency_injector import providers, containers

from src.database.repositories import UserRepository, ChannelRepository
from src.services import StartService, BindService, JoinService, PostService

session_context: ContextVar[AsyncSession] = ContextVar("session_context")

class Container(containers.DeclarativeContainer):
    config = providers.Configuration()
    bot = providers.Dependency(instance_of=Bot)

    db_session = providers.Factory(lambda: session_context.get(None))

    # repositories
    user_repo = providers.Factory(UserRepository, session=db_session)
    channel_repo = providers.Factory(ChannelRepository, session=db_session)

    # services
    start_service = providers.Factory(StartService, channel_repo=channel_repo)
    bind_service = providers.Factory(BindService, channel_repo=channel_repo)
    join_service = providers.Factory(JoinService, channel_repo=channel_repo)
    post_service = providers.Singleton(PostService, channel_repo=channel_repo)