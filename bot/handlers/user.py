import asyncio
import itertools
import re

from aiogram import F, Router
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from bot import database as db
from bot.keyboards import (
    language_keyboard,
    phone_request_keyboard,
    remove_keyboard,
    role_keyboard,
)
from bot.states import AwaitingPhone
from bot.texts import ROLE_LABELS, role_label, t
from bot.utils import user_link

PHONE_DELAY_SECONDS = 10

router = Router(name="user")

PHONE_REGEX = re.compile(r"^\+?\d[\d\s\-()]{6,17}\d$")

# Reverse lookup: role button text (in either language) -> role key.
ROLE_TEXT_TO_KEY = {
    label: role
    for role, labels in ROLE_LABELS.items()
    for label in labels.values()
}


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        f"{t('choose_language', 'uz')}\n{t('choose_language', 'ru')}",
        reply_markup=language_keyboard(),
    )


@router.callback_query(F.data.startswith("lang:"))
async def choose_language(callback: CallbackQuery, state: FSMContext) -> None:
    language = callback.data.split(":", 1)[1]

    user = await db.upsert_user(
        tg_id=callback.from_user.id,
        username=callback.from_user.username,
        full_name=callback.from_user.full_name,
        language=language,
    )

    if user["is_new"]:
        await notify_new_member(callback.bot, user)

    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.message.answer(t("who_are_you", language), reply_markup=role_keyboard(language))
    await callback.answer()


async def notify_new_member(bot, user) -> None:
    channel = await db.get_active_channel(purpose="new_members")
    if channel is None:
        return

    link = user_link(user["full_name"], user["username"], user["tg_id"])
    text = f"🆕 <b>Yangi a'zo</b>\n\n👤 {link}"

    try:
        await bot.send_message(chat_id=channel["chat_id"], text=text)
    except Exception:
        pass


async def _replay_items(bot, chat_id: int, items: list[dict]) -> None:
    """Replay a post's items in order, exactly as the admin sent them.
    Consecutive items that share the same media_group_id were originally sent
    together as one album (e.g. several photos in one go), so they are
    replayed together via copy_messages to keep them grouped as one album for
    the user, instead of arriving as separate messages one by one."""
    for group_key, group_iter in itertools.groupby(items, key=lambda i: i.get("media_group_id")):
        group = list(group_iter)
        if group_key and len(group) > 1:
            try:
                await bot.copy_messages(
                    chat_id=chat_id,
                    from_chat_id=group[0]["chat_id"],
                    message_ids=[g["message_id"] for g in group],
                )
            except Exception:
                pass
        else:
            for item in group:
                try:
                    await bot.copy_message(
                        chat_id=chat_id,
                        from_chat_id=item["chat_id"],
                        message_id=item["message_id"],
                    )
                except Exception:
                    pass


@router.message(StateFilter(None), F.text.in_(ROLE_TEXT_TO_KEY))
async def choose_role(message: Message, state: FSMContext) -> None:
    role = ROLE_TEXT_TO_KEY[message.text]
    user = await db.get_user_by_tg_id(message.from_user.id)
    if user is None:
        return

    language = user["language"] or "uz"
    await db.set_user_role(message.from_user.id, role)

    # These are informational "posts" added from the admin panel - we are not
    # asking the user anything here, just showing them the info for their role.
    # Each post can contain any number of messages of any content type, sent in
    # the exact order the admin originally sent them, replayed as-is (albums
    # replayed as albums, everything else message-by-message).
    fields = await db.get_active_fields(role, language)
    for field in fields:
        await _replay_items(message.bot, message.chat.id, field["items"])

    await asyncio.sleep(PHONE_DELAY_SECONDS)

    if user["phone"]:
        # Phone number was already collected before (on a previous role pick,
        # or a previous visit) - never ask for it again.
        await state.clear()
        return

    await state.set_state(AwaitingPhone.waiting)
    await state.update_data(language=language)
    await message.answer(t("form_done_ask_phone", language), reply_markup=phone_request_keyboard(language))


@router.message(F.contact)
async def receive_contact(message: Message, state: FSMContext) -> None:
    user = await db.get_user_by_tg_id(message.from_user.id)
    if user is None:
        return
    language = user["language"] or "uz"

    if message.contact.user_id != message.from_user.id:
        await message.answer(t("contact_must_be_own", language))
        return

    await db.set_user_phone(message.from_user.id, message.contact.phone_number)
    await state.clear()
    await message.answer(t("thanks_after_contact", language), reply_markup=remove_keyboard())

    await forward_lead_to_channel(message, user, language, message.contact.phone_number)


@router.message(AwaitingPhone.waiting, F.text)
async def receive_phone_text(message: Message, state: FSMContext) -> None:
    user = await db.get_user_by_tg_id(message.from_user.id)
    if user is None:
        return
    language = user["language"] or "uz"

    phone = (message.text or "").strip()
    if not PHONE_REGEX.match(phone):
        await message.answer(t("invalid_phone", language))
        return

    await db.set_user_phone(message.from_user.id, phone)
    await state.clear()
    await message.answer(t("thanks_after_contact", language), reply_markup=remove_keyboard())

    await forward_lead_to_channel(message, user, language, phone)


async def forward_lead_to_channel(message: Message, user, language: str, phone: str) -> None:
    channel = await db.get_active_channel(purpose="leads")
    if channel is None:
        return

    link = user_link(user["full_name"], user["username"], user["tg_id"])
    lines = [
        "🆕 <b>Yangi murojaat</b>" if language == "uz" else "🆕 <b>Новая заявка</b>",
        "",
        f"👤 {link}",
        f"🗂 {role_label(user['role'], language)}",
        f"📞 {phone}",
    ]

    text = "\n".join(line for line in lines if line is not None)

    try:
        await message.bot.send_message(chat_id=channel["chat_id"], text=text)
    except Exception:
        # Bot might have been removed as admin from the channel, or chat_id invalid.
        # We swallow the error here so the user still gets their "thank you" message;
        # admins can re-add the channel via /admin -> Kanal.
        pass
