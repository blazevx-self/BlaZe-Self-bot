import aiogram.exceptions

from aiogram import Bot
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.types import ChatMemberUpdated

from src.configs.yaml_loader import cfg

from src.core.enums.status import ResultStatus
from src.types.start_result import StartResult

from src.database.repositories.channel import ChannelRepository

from src.utils.channel_link import channel_title_link
from src.utils.plural import subscribers_word

_ACTIVE = (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.CREATOR)
_GONE = (ChatMemberStatus.LEFT, ChatMemberStatus.KICKED, ChatMemberStatus.MEMBER)

class BindService:
    def __init__(self, channel_repo: ChannelRepository):
        self.channel_repo = channel_repo

    @staticmethod
    def _is_our_channel(event: ChatMemberUpdated, bot: Bot) -> bool:
        return (
            event.chat.type == ChatType.CHANNEL
            and event.new_chat_member.user.id == bot.id
        )

    async def _reject_if_cannot_bind(self, bot: Bot, chat_id: int, actor_id: int) -> StartResult | None:
        try:
            member = await bot.get_chat_member(chat_id, actor_id)
        except (
            aiogram.exceptions.TelegramForbiddenError,
            aiogram.exceptions.TelegramBadRequest
        ):
            return None

        if member.status != ChatMemberStatus.CREATOR:
            await bot.leave_chat(chat_id)
            return StartResult(
                status=ResultStatus.NOT_CREATOR,
                text=cfg["message"]["start"]["not_creator"],
            )

        existing = await self.channel_repo.get_by_owner(actor_id)

        if existing is not None and existing.is_active and existing.chat_id != chat_id:
            await bot.leave_chat(chat_id)
            return StartResult(
                status=ResultStatus.ALREADY_BOUND,
                text=cfg["message"]["start"]["already_bound"],
            )

        return None

    async def _attach(self, owner_id, chat_id, title, username):
        existing = await self.channel_repo.get_by_owner(owner_id)

        if existing is not None and not existing.is_active and existing.chat_id != chat_id:
            return await self.channel_repo.rebind(owner_id, chat_id, title, username)

        return await self.channel_repo.upsert(chat_id, owner_id, title, username)

    async def handle(self, event: ChatMemberUpdated, bot: Bot) -> StartResult | None:
        if not self._is_our_channel(event, bot):
            return None

        chat_id = event.chat.id
        old, new = event.old_chat_member.status, event.new_chat_member.status

        if new in _GONE and old in _ACTIVE:
            await self.channel_repo.deactivate(chat_id)
            return None

        if new not in _ACTIVE or old in _ACTIVE:
            return None

        actor = event.from_user

        if actor is None:
            return None

        denied = await self._reject_if_cannot_bind(bot, chat_id, actor.id)

        if denied is not None:
            return denied

        channel = await self._attach(
            actor.id,
            chat_id,
            event.chat.title or str(chat_id),
            event.chat.username
        )

        try:
            members = await bot.get_chat_member_count(channel.chat_id)
            chat = await bot.get_chat(channel.chat_id)
        except aiogram.exceptions.TelegramAPIError:
            members = 0
            chat = None

        description = ""
        pending = 0

        if chat is not None:
            description = chat.description or ""
            pending = getattr(chat, "pending_join_request_count", None) or 0

        return StartResult(
            status=ResultStatus.SUCCESS,
            text=cfg["message"]["start"]["bound"].format(
                title=channel_title_link(
                    channel.title, channel.username, channel.chat_id
                ),
                members=members,
                subscribers=subscribers_word(members),
                description=description or "—",
                pending=pending
            )
        )

    async def unbind(self, owner_telegram_id: int, bot: Bot) -> StartResult:
        texts = cfg["message"]["start"]
        channel = await self.channel_repo.get_by_owner(owner_telegram_id)

        if channel is not None:
            await self.channel_repo.deactivate(channel.chat_id)

            try:
                await bot.leave_chat(channel.chat_id)
            except aiogram.exceptions.TelegramAPIError:
                pass

        return StartResult(
            status=ResultStatus.NEED_CONNECT,
            text=texts["disconnected"]
        )