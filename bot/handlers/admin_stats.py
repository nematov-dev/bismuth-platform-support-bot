from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot import database as db
from bot.keyboards import admin_back_keyboard
from bot.middlewares import IsAdmin

router = Router(name="admin_stats")
router.callback_query.filter(IsAdmin())


@router.callback_query(F.data == "admin:stats")
async def show_stats(callback: CallbackQuery) -> None:
    stats = await db.get_stats()

    by_role = stats["by_role"]
    by_lang = stats["by_lang"]

    text = (
        "📊 <b>Statistika</b>\n\n"
        f"👥 Jami foydalanuvchilar: <b>{stats['total']}</b>\n"
        f"📞 Telefon qoldirganlar: <b>{stats['with_phone']}</b>\n\n"
        f"🧑‍💼 Tadbirkor: <b>{by_role.get('entrepreneur', 0)}</b>\n"
        f"📋 Deklarant: <b>{by_role.get('declarant', 0)}</b>\n\n"
        f"🇺🇿 O'zbekcha: <b>{by_lang.get('uz', 0)}</b>\n"
        f"🇷🇺 Ruscha: <b>{by_lang.get('ru', 0)}</b>"
    )
    await callback.message.edit_text(text, reply_markup=admin_back_keyboard())
    await callback.answer()
