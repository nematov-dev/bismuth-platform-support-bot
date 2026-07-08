from aiogram.fsm.state import State, StatesGroup


class AwaitingPhone(StatesGroup):
    """User has seen the role info text and is expected to share/type a phone number."""
    waiting = State()


class AdminBroadcastStates(StatesGroup):
    waiting_text = State()


class AdminChannelStates(StatesGroup):
    waiting_forward = State()


class AdminFieldStates(StatesGroup):
    """Collecting an arbitrary number of messages (any content type) for one
    post. Uzbek and Russian posts are added independently of each other, one
    language at a time. Ends when admin presses "Tugatdim"."""
    collecting = State()
