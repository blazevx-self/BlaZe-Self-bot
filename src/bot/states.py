from aiogram.fsm.state import State, StatesGroup

class PostStates(StatesGroup):
    waiting_text = State()
    confirm = State()