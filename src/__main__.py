import asyncio

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from src.containers import Container
from src.configs.settings import settings

from src.database.database import (
   session_factory,
   create_tables,
   engine,
   reset_database
)

from src.bot.routers.routes import all_routers

from src.bot.middlewares import (
    DatabaseMiddleware,
    SyncEntityUserMiddleware,
    LoggingMiddleware,
    MessageFloodMiddleware,
    CallbackSpamMiddleware,
)
from src.utils.logger import system_logger, database_logger

async def on_startup():
    system_logger.info("[SYSTEM] Bot started")

async def on_shutdown():
    system_logger.info("[SYSTEM] Bot stopped")

async def init_database(reset: bool = False):
    if reset:
        await reset_database(engine)
        database_logger.info("[DB] Database reset")
    else:
        await create_tables(engine)
        database_logger.info("[DB] Database created")

async def setup_middleware(dp: Dispatcher) -> None:
    dp.update.middleware(DatabaseMiddleware(session_factory=session_factory))

    dp.message.middleware(SyncEntityUserMiddleware())
    dp.callback_query.middleware(SyncEntityUserMiddleware())

    dp.message.middleware(LoggingMiddleware())
    dp.callback_query.middleware(LoggingMiddleware())

    dp.callback_query.middleware(CallbackSpamMiddleware())
    dp.message.middleware(MessageFloodMiddleware())

async def main():
    bot = Bot(
        token=settings.BOT_TOKEN.get_secret_value(),
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML,
            link_preview_is_disabled=True
        )
    )

    container = Container(bot=bot)

    container.wire(
        modules=[__name__],
        packages=[
            "src.bot.routers",
            "src.bot.middlewares"
        ]
    )

    try:
        await init_database(reset=False)

        dp = Dispatcher()

        await setup_middleware(dp)

        dp.include_routers(*all_routers)
        system_logger.info("[SYSTEM] Loaded %d routers", len(all_routers))

        system_logger.info("[SYSTEM] Starting polling...")
        await dp.start_polling(
            bot, on_startup=on_startup,
            on_shutdown=on_shutdown, allowed_updates=dp.resolve_used_update_types()
        )
    except Exception as e:
        system_logger.exception(f"[SYSTEM] Fatal error: {e}")
        raise

    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        system_logger.info("[SYSTEM] Interrupted by Ctrl+C")