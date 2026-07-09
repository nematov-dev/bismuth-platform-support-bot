from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from bot.texts import ROLE_LABELS, t

LANGUAGE_UZ_BUTTON = "🇺🇿 O'zbek"
LANGUAGE_RU_BUTTON = "🇷🇺 Русский"


def language_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=LANGUAGE_UZ_BUTTON, callback_data="lang:uz"),
                InlineKeyboardButton(text=LANGUAGE_RU_BUTTON, callback_data="lang:ru"),
            ]
        ]
    )


def role_keyboard(language: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=ROLE_LABELS["entrepreneur"][language]),
                KeyboardButton(text=ROLE_LABELS["declarant"][language]),
            ],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def phone_request_keyboard(language: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t("send_phone_button", language), request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def remove_keyboard() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()


# ---------------------------------------------------------------------------
# Admin keyboards
# ---------------------------------------------------------------------------

def admin_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📊 Statistika", callback_data="admin:stats")],
            [InlineKeyboardButton(text="📢 Xabar yuborish (barchaga)", callback_data="admin:broadcast")],
            [InlineKeyboardButton(text="📡 Kanal", callback_data="admin:channel")],
            [InlineKeyboardButton(text="ℹ️ Botga ma'lumot qo'shish", callback_data="admin:fields")],
        ]
    )


def admin_back_keyboard(callback_data: str = "admin:menu") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⬅️ Orqaga", callback_data=callback_data)]]
    )


def broadcast_list_keyboard(broadcasts) -> InlineKeyboardMarkup:
    rows = []
    for b in broadcasts:
        status = "✅" if b["sent_at"] else "🕓"
        preview = b["text"][:25].replace("\n", " ")
        rows.append([
            InlineKeyboardButton(text=f"{status} #{b['id']} {preview}", callback_data=f"admin:broadcast:view:{b['id']}")
        ])
    rows.append([InlineKeyboardButton(text="➕ Yangi xabar", callback_data="admin:broadcast:new")])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def broadcast_item_keyboard(broadcast_id: int, already_sent: bool) -> InlineKeyboardMarkup:
    rows = []
    if not already_sent:
        rows.append([InlineKeyboardButton(text="📤 Yuborish", callback_data=f"admin:broadcast:send:{broadcast_id}")])
    rows.append([InlineKeyboardButton(text="🗑 O'chirish", callback_data=f"admin:broadcast:del:{broadcast_id}")])
    rows.append([InlineKeyboardButton(text="⬅️ Ro'yxatga", callback_data="admin:broadcast")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def channel_purpose_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📥 Murojaatlar kanali", callback_data="admin:channel:purpose:leads")],
            [InlineKeyboardButton(text="🆕 Yangi a'zolar kanali", callback_data="admin:channel:purpose:new_members")],
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin:menu")],
        ]
    )


def channel_menu_keyboard(purpose: str, has_channel: bool) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text="➕ Kanal qo'shish", callback_data=f"admin:channel:add:{purpose}")]]
    if has_channel:
        rows.append([InlineKeyboardButton(text="🗑 Kanalni o'chirish", callback_data=f"admin:channel:remove:{purpose}")])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin:channel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def fields_role_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🧑‍💼 TIF ishtirokchisi", callback_data="admin:fields:role:entrepreneur")],
            [InlineKeyboardButton(text="📋 Bojxona brokeri", callback_data="admin:fields:role:declarant")],
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin:menu")],
        ]
    )


def fields_list_keyboard(role: str, fields) -> InlineKeyboardMarkup:
    rows = []
    for f in fields:
        if f["count_uz"]:
            flag, count, preview = "🇺🇿", f["count_uz"], f["preview_uz"]
        else:
            flag, count, preview = "🇷🇺", f["count_ru"], f["preview_ru"]
        preview = (preview or "")[:20]
        label = f"{flag} ({count} ta) {preview}".strip()
        rows.append([
            InlineKeyboardButton(text=label, callback_data="admin:fields:noop"),
            InlineKeyboardButton(text="🗑", callback_data=f"admin:fields:del:{f['id']}:{role}"),
        ])
    rows.append([
        InlineKeyboardButton(text="➕ 🇺🇿 Ma'lumot qo'shish", callback_data=f"admin:fields:new:{role}:uz"),
        InlineKeyboardButton(text="➕ 🇷🇺 Ma'lumot qo'shish", callback_data=f"admin:fields:new:{role}:ru"),
    ])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin:fields")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def finish_collecting_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="✅ Tugatdim", callback_data="admin:fields:finish")]]
    )
