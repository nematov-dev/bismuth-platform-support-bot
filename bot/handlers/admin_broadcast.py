import asyncio

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot import database as db
from bot.keyboards import admin_back_keyboard, broadcast_item_keyboard, broadcast_list_keyboard
from bot.middlewares import IsAdmin
from bot.states import AdminBroadcastStates

router = Router(name="admin_broadcast")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.callback_query(F.data == "admin:broadcast")
async def show_broadcast_list(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    broadcasts = await db.list_broadcasts()
    text = "📢 <b>Xabarlar</b>\n\n✅ - yuborilgan, 🕓 - qoralama"
    await callback.message.edit_text(text, reply_markup=broadcast_list_keyboard(broadcasts))
    await callback.answer()


@router.callback_query(F.data == "admin:broadcast:new")
async def ask_broadcast_text(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminBroadcastStates.waiting_text)
    await callback.message.edit_text(
        "✍️ Yangi xabar matnini yuboring (HTML formatlash mumkin).\n\n"
        "Rasm ostiga matn (caption) qilib ham yuborishingiz mumkin — rasm bilan birga saqlanadi.",
        reply_markup=admin_back_keyboard("admin:broadcast"),
    )
    await callback.answer()


@router.message(AdminBroadcastStates.waiting_text, F.photo)
async def save_broadcast_photo(message: Message, state: FSMContext) -> None:
    if not message.caption:
        await message.answer(
            "❗️ Rasm ostiga matn (caption) yozing — bu xabar matni sifatida saqlanadi."
        )
        return

    photo_file_id = message.photo[-1].file_id
    await db.add_broadcast(
        text=message.html_text,
        created_by=message.from_user.id,
        photo_file_id=photo_file_id,
    )
    await state.clear()
    broadcasts = await db.list_broadcasts()
    await message.answer(
        "✅ Xabar (rasm bilan) qo'shildi (qoralama sifatida saqlandi).",
        reply_markup=broadcast_list_keyboard(broadcasts),
    )


@router.message(AdminBroadcastStates.waiting_text, F.text)
async def save_broadcast_text(message: Message, state: FSMContext) -> None:
    await db.add_broadcast(text=message.html_text or message.text or "", created_by=message.from_user.id)
    await state.clear()
    broadcasts = await db.list_broadcasts()
    await message.answer(
        "✅ Xabar qo'shildi (qoralama sifatida saqlandi).",
        reply_markup=broadcast_list_keyboard(broadcasts),
    )


@router.message(AdminBroadcastStates.waiting_text)
async def reject_unsupported_broadcast_input(message: Message, state: FSMContext) -> None:
    """Stickers, documents, voice messages etc. are not supported as broadcasts."""
    await message.answer(
        "❗️ Faqat matn yoki rasm (caption bilan) qabul qilinadi. Iltimos, shu ko'rinishda yuboring."
    )


@router.callback_query(F.data.startswith("admin:broadcast:view:"))
async def view_broadcast(callback: CallbackQuery) -> None:
    broadcast_id = int(callback.data.rsplit(":", 1)[1])
    broadcast = await db.get_broadcast(broadcast_id)
    if broadcast is None:
        await callback.answer("Xabar topilmadi.", show_alert=True)
        return

    status = (
        f"✅ Yuborilgan ({broadcast['sent_count']} ta foydalanuvchiga)"
        if broadcast["sent_at"]
        else "🕓 Hali yuborilmagan"
    )
    photo_note = "🖼 <i>Rasm biriktirilgan</i>\n\n" if broadcast["photo_file_id"] else ""
    text = f"{status}\n\n{photo_note}{broadcast['text']}"
    await callback.message.edit_text(
        text, reply_markup=broadcast_item_keyboard(broadcast_id, already_sent=bool(broadcast["sent_at"]))
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:broadcast:del:"))
async def delete_broadcast(callback: CallbackQuery) -> None:
    broadcast_id = int(callback.data.rsplit(":", 1)[1])
    await db.delete_broadcast(broadcast_id)
    broadcasts = await db.list_broadcasts()
    await callback.message.edit_text(
        "🗑 Xabar o'chirildi.\n\n📢 <b>Xabarlar</b>", reply_markup=broadcast_list_keyboard(broadcasts)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:broadcast:send:"))
async def send_broadcast(callback: CallbackQuery) -> None:
    broadcast_id = int(callback.data.rsplit(":", 1)[1])
    broadcast = await db.get_broadcast(broadcast_id)
    if broadcast is None:
        await callback.answer("Xabar topilmadi.", show_alert=True)
        return

    await callback.answer("Yuborilmoqda...")
    await callback.message.edit_text(f"⏳ Yuborilmoqda...\n\n{broadcast['text']}")

    tg_ids = await db.get_all_user_tg_ids()
    sent = 0
    for tg_id in tg_ids:
        try:
            if broadcast["photo_file_id"]:
                await callback.bot.send_photo(
                    chat_id=tg_id, photo=broadcast["photo_file_id"], caption=broadcast["text"]
                )
            else:
                await callback.bot.send_message(chat_id=tg_id, text=broadcast["text"])
            sent += 1
        except Exception:
            pass
        await asyncio.sleep(0.05)  # simple throttle to stay under Telegram rate limits

    await db.mark_broadcast_sent(broadcast_id, sent)
    await callback.message.edit_text(
        f"✅ Yuborildi: {sent}/{len(tg_ids)} foydalanuvchiga.\n\n{broadcast['text']}",
        reply_markup=broadcast_item_keyboard(broadcast_id, already_sent=True),
    )
