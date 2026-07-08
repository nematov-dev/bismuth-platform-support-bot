from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, MessageOriginChannel

from bot import database as db
from bot.keyboards import admin_back_keyboard, channel_menu_keyboard, channel_purpose_keyboard
from bot.middlewares import IsAdmin
from bot.states import AdminChannelStates

router = Router(name="admin_channel")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

PURPOSE_TITLES = {
    "leads": "📥 Murojaatlar kanali",
    "new_members": "🆕 Yangi a'zolar kanali",
}


async def _render_channel_menu(callback: CallbackQuery, purpose: str) -> None:
    channel = await db.get_active_channel(purpose=purpose)
    title = PURPOSE_TITLES[purpose]
    if channel:
        text = f"{title}\n\nJoriy kanal: <b>{channel['title']}</b>\nID: <code>{channel['chat_id']}</code>"
    else:
        text = f"{title}\n\nHozircha kanal ulanmagan."
    await callback.message.edit_text(text, reply_markup=channel_menu_keyboard(purpose, has_channel=bool(channel)))


@router.callback_query(F.data == "admin:channel")
async def show_channel_purposes(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "📡 <b>Kanallar</b>\n\nQaysi kanalni sozlaymiz?",
        reply_markup=channel_purpose_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:channel:purpose:"))
async def show_channel_menu(callback: CallbackQuery, state: FSMContext) -> None:
    purpose = callback.data.rsplit(":", 1)[1]
    await state.clear()
    await _render_channel_menu(callback, purpose)
    await callback.answer()


@router.callback_query(F.data.startswith("admin:channel:add:"))
async def ask_forward_from_channel(callback: CallbackQuery, state: FSMContext) -> None:
    purpose = callback.data.rsplit(":", 1)[1]
    await state.update_data(purpose=purpose)
    await state.set_state(AdminChannelStates.waiting_forward)
    await callback.message.edit_text(
        f"📡 <b>{PURPOSE_TITLES[purpose]}</b>\n\n"
        "Botni kerakli kanalga <b>administrator</b> qilib qo'shing, so'ng o'sha kanaldan "
        "istalgan xabarni shu botga forward (uzatib) yuboring.",
        reply_markup=admin_back_keyboard(f"admin:channel:purpose:{purpose}"),
    )
    await callback.answer()


@router.message(AdminChannelStates.waiting_forward)
async def receive_forwarded_channel_message(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    purpose = data.get("purpose", "leads")

    origin = message.forward_origin
    if not isinstance(origin, MessageOriginChannel):
        await message.answer(
            "❗️ Iltimos, kanaldagi biror xabarni shu yerga forward qiling (kanal turi bo'lishi kerak)."
        )
        return
    chat = origin.chat

    try:
        member = await message.bot.get_chat_member(chat.id, message.bot.id)
        is_admin = member.status in ("administrator", "creator")
    except Exception:
        is_admin = False

    if not is_admin:
        await message.answer(
            "❗️ Bot bu kanalda administrator emas. Avval botni kanalga admin qilib qo'shing, keyin qayta urinib ko'ring."
        )
        return

    await db.add_channel(chat_id=chat.id, title=chat.title or str(chat.id), added_by=message.from_user.id, purpose=purpose)
    await state.clear()
    await message.answer(f"✅ {PURPOSE_TITLES[purpose]} ulandi: <b>{chat.title}</b>")


@router.callback_query(F.data.startswith("admin:channel:remove:"))
async def remove_channel(callback: CallbackQuery) -> None:
    purpose = callback.data.rsplit(":", 1)[1]
    await db.remove_active_channel(purpose=purpose)
    await _render_channel_menu(callback, purpose)
    await callback.answer("Kanal o'chirildi.")
