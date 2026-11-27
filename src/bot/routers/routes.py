from src.bot.routers.common import start, help, bind, join

all_routers = (
    start.router,
    help.router,
    bind.router,
    join.router,
)

__all__ = ["all_routers"]