"""All user-facing UI strings, in Uzbek and Russian."""

ROLE_LABELS = {
    "entrepreneur": {"uz": "🧑‍💼 TIF ishtirokchisi", "ru": "🧑‍💼 Участник ВЭД"},
    "declarant": {"uz": "📋 Bojxona brokeri", "ru": "📋 Таможенный брокер"},
}

T = {
    "choose_language": {
        "uz": "Assalomu alaykum! Tilni tanlang:",
        "ru": "Здравствуйте! Выберите язык:",
    },
    "language_set": {
        "uz": "Til: O'zbekcha ✅",
        "ru": "Язык: Русский ✅",
    },
    "who_are_you": {
        "uz": "Siz kimsiz?",
        "ru": "Кто вы?",
    },
    "form_intro": {
        "uz": "Quyidagi savollarga javob bering.",
        "ru": "Пожалуйста, ответьте на следующие вопросы.",
    },
    "form_no_fields": {
        "uz": "Hozircha savollar qo'shilmagan. Iltimos keyinroq urinib ko'ring.",
        "ru": "Пока вопросы не добавлены. Пожалуйста, попробуйте позже.",
    },
    "form_done_ask_phone": {
        "uz": "Batafsil ma'lumot olish uchun telefon raqamingizni yozib qoldiring "
              "yoki pastdagi tugmani bosing.",
        "ru": "Чтобы получить подробную информацию, напишите свой номер телефона "
              "или нажмите кнопку ниже.",
    },
    "invalid_phone": {
        "uz": "❗️ Raqam noto'g'ri ko'rinishda. Masalan: +998901234567 shaklida yozing, "
              "yoki pastdagi tugmani bosing.",
        "ru": "❗️ Неверный формат номера. Например: +998901234567, "
              "или нажмите на кнопку ниже.",
    },
    "send_phone_button": {
        "uz": "📞 Telefon raqamni yuborish",
        "ru": "📞 Отправить номер телефона",
    },
    "thanks_after_contact": {
        "uz": "Rahmat! Mutaxassislarimiz siz bilan tez orada bog'lanishadi.",
        "ru": "Спасибо! Наши специалисты свяжутся с вами в ближайшее время.",
    },
    "contact_must_be_own": {
        "uz": "Iltimos, faqat o'zingizning telefon raqamingizni yuboring.",
        "ru": "Пожалуйста, отправьте только свой собственный номер телефона.",
    },
    "restart_hint": {
        "uz": "Boshidan boshlash uchun /start buyrug'ini yuboring.",
        "ru": "Чтобы начать заново, отправьте команду /start.",
    },
    "not_admin": {
        "uz": "Bu buyruq faqat administratorlar uchun.",
        "ru": "Эта команда доступна только администраторам.",
    },
}


def t(key: str, language: str) -> str:
    entry = T.get(key, {})
    return entry.get(language, entry.get("uz", key))


def role_label(role: str, language: str) -> str:
    entry = ROLE_LABELS.get(role, {})
    return entry.get(language, role)
