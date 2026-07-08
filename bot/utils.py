"""Small shared helpers."""
from aiogram.utils.markdown import hlink


def user_link(full_name: str, username: str | None, tg_id: int) -> str:
    """HTML link that opens a direct chat with the user when tapped.

    Uses the public @username link if available (always resolvable), and
    falls back to a `tg://user?id=...` deep link otherwise.
    """
    name = full_name or str(tg_id)
    if username:
        return hlink(name, f"https://t.me/{username}")
    return hlink(name, f"tg://user?id={tg_id}")
