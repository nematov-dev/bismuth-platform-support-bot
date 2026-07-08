from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot import database as db
from bot.keyboards import (
    admin_back_keyboard,
    fields_list_keyboard,
    fields_role_keyboard,
    finish_collecting_keyboard,
)
from bot.middlewares import IsAdmin
from bot.states import AdminFieldStates

router = Router(name="admin_fields")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

ROLE_TITLES = {"entrepreneur": "🧑‍💼 Tadbirkor", "declarant": "📋 Deklarant"}
LANG_TITLES = {"uz": "o'zbekcha", "ru": "ruscha"}


def _fields_list_text(role: str, fields) -> str:
    lines = [f"ℹ️ <b>{ROLE_TITLES[role]} - ma'lumotlar</b>", ""]
    if not fields:
        lines.append("Hozircha ma'lumot qo'shilmagan.")
    else:
        for f in fields:
            if f["count_uz"]:
                lines.append(f"🇺🇿 ({f['count_uz']} ta xabar) {f['preview_uz'] or ''}")
            if f["count_ru"]:
                lines.append(f"🇷🇺 ({f['count_ru']} ta xabar) {f['preview_ru'] or ''}")
    return "\n".join(lines)


async def _render_fields_list(message_or_callback, role: str, *, via_callback: bool) -> None:
    fields = await db.get_fields_for_role(role)
    text = _fields_list_text(role, fields)
    markup = fields_list_keyboard(role, fields)
    if via_callback:
        await message_or_callback.message.edit_text(text, reply_markup=markup)
    else:
        await message_or_callback.answer(text, reply_markup=markup)


@router.callback_query(F.data == "admin:fields")
async def show_fields_roles(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "ℹ️ <b>Botga ma'lumot qo'shish</b>\n\nQaysi rol uchun ma'lumot qo'shamiz?",
        reply_markup=fields_role_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:fields:role:"))
async def show_role_fields(callback: CallbackQuery, state: FSMContext) -> None:
    role = callback.data.rsplit(":", 1)[1]
    await state.clear()
    await _render_fields_list(callback, role, via_callback=True)
    await callback.answer()


@router.callback_query(F.data == "admin:fields:noop")
async def noop(callback: CallbackQuery) -> None:
    await callback.answer()


@router.callback_query(F.data.startswith("admin:fields:new:"))
async def start_collecting(callback: CallbackQuery, state: FSMContext) -> None:
    _, _, _, role, language = callback.data.split(":")
    await state.update_data(role=role, language=language, items=[])
    await state.set_state(AdminFieldStates.collecting)
    await callback.message.edit_text(
        f"✍️ <b>{LANG_TITLES[language]}</b> ma'lumotni yuboring.\n\n"
        "Istalgan turdagi va sondagi xabar yuborishingiz mumkin (matn, rasm, video, fayl va h.k.) — "
        "har biri tartibi bilan saqlanadi. Yuborib bo'lgach, pastdagi tugmani bosing.",
        reply_markup=finish_collecting_keyboard(),
    )
    await callback.answer()


@router.message(AdminFieldStates.collecting)
async def collect_item(message: Message, state: FSMContext) -> None:
    """Accept any content type and append it to the in-progress post, in order."""
    data = await state.get_data()
    items = data.get("items", [])
    items.append(
        {
            "chat_id": message.chat.id,
            "message_id": message.message_id,
            "media_group_id": message.media_group_id,
            "preview": message.text or message.caption or f"[{message.content_type}]",
        }
    )
    await state.update_data(items=items)
    await message.answer(
        f"✅ Qabul qilindi ({len(items)} ta). Yana yuborishingiz mumkin, "
        "yoki tugatish uchun tugmani bosing.",
        reply_markup=finish_collecting_keyboard(),
    )


@router.callback_query(AdminFieldStates.collecting, F.data == "admin:fields:finish")
async def finish_collecting(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    role = data.get("role")
    language = data.get("language")
    items = data.get("items", [])

    if not items:
        await callback.answer("Hech narsa yuborilmadi, bekor qilindi.", show_alert=True)
        await state.clear()
        await show_role_fields_by_role(callback, role)
        return

    await db.create_post(role=role, language=language, items=items)
    await state.clear()

    await callback.answer("✅ Saqlandi.")
    await show_role_fields_by_role(callback, role)


async def show_role_fields_by_role(callback: CallbackQuery, role: str) -> None:
    await _render_fields_list(callback, role, via_callback=True)


@router.callback_query(F.data.startswith("admin:fields:del:"))
async def delete_field(callback: CallbackQuery, state: FSMContext) -> None:
    _, _, _, field_id, role = callback.data.split(":")
    await db.delete_form_field(int(field_id))
    await _render_fields_list(callback, role, via_callback=True)
    await callback.answer("O'chirildi.")
