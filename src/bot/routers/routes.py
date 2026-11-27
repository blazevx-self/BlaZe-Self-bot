from src.bot.routers.common import start, help, bind, join, post

all_routers = (
    start.router,
    help.router,
    bind.router,
    join.router,
    post.router,
)

__all__ = ["all_routers"]