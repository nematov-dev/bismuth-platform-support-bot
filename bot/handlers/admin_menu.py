from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.keyboards import admin_menu_keyboard
from bot.middlewares import IsAdmin

router = Router(name="admin_menu")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

ADMIN_TITLE = "⚙️ <b>Admin panel</b>\n\nKerakli bo'limni tanlang:"


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(ADMIN_TITLE, reply_markup=admin_menu_keyboard())


@router.callback_query(F.data == "admin:menu")
async def back_to_admin_menu(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(ADMIN_TITLE, reply_markup=admin_menu_keyboard())
    await callback.answer()
