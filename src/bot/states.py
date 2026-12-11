from aiogram.fsm.state import State, StatesGroup

class PostStates(StatesGroup):
    waiting_text = State()
    waiting_url = State()
    waiting_last_edit = State()
    confirm = State()