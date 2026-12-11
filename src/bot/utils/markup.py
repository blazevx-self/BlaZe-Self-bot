from src.core.enums.status import ResultStatus
from src.bot.keyboards.start import menu_keyboard, connect_keyboard

def menu_markup(status: ResultStatus, username: str | None):
    if status == ResultStatus.NEED_CONNECT:
        return connect_keyboard(username or "")
    return menu_keyboard()
