# Bismuth Platform Bot

Rasmiy Telegram bot: til tanlash (O'zbek / Rus) → foydalanuvchi turi (Tadbirkor / Deklarant) →
admin panelda qo'shilgan savollarga javob → telefon raqam so'rash → to'liq ma'lumot (ism, rol,
raqam, javoblar) belgilangan Telegram kanaliga yuboriladi.

Admin panel alohida web ilova emas — botning o'zida, faqat `ADMIN_IDS` da ko'rsatilgan
foydalanuvchilar uchun `/admin` buyrug'i orqali ishlaydi.

## Imkoniyatlar

- **Til tanlash**: `/start` bosilganda O'zbekcha / Ruscha tanlanadi, keyingi barcha menyular shu tilda.
- **Rol tanlash**: Tadbirkor / Deklarant — har biri uchun savollar alohida.
- **Dinamik forma**: savollarni admin panel orqali xohlagancha qo'shish/o'chirish mumkin,
  har bir savol uz va ru tillarida alohida kiritiladi.
- **Telefon raqam**: forma to'ldirilgach, "📞 Telefon raqamni yuborish" tugmasi chiqadi. Foydalanuvchi
  yo tugmani bosib kontaktini ulashishi, yoki raqamni oddiy matn sifatida yozib yuborishi mumkin —
  ikkalasi ham qabul qilinadi. Raqam qabul qilingach, barcha ma'lumotlar (ism, username, rol,
  telefon, javoblar) sozlangan Telegram kanaliga avtomatik yuboriladi.
- **Admin panel** (`/admin`):
  - 📊 Statistika — jami foydalanuvchilar, rol/til bo'yicha taqsimot, telefon qoldirganlar soni.
  - 📢 Xabar yuborish — barcha foydalanuvchilarga xabar qo'shish, ko'rish, o'chirish va yuborish.
  - 📡 Kanal — ikkita mustaqil kanal ulanadi: **📥 Murojaatlar kanali** (telefon qoldirgan
    foydalanuvchi ma'lumotlari) va **🆕 Yangi a'zolar kanali** (botga birinchi marta kirgan har bir
    kishi haqida xabar). Har ikkala kanaldagi xabarda foydalanuvchi ismi bosiladigan havola —
    bosilganda to'g'ridan-to'g'ri o'sha kishi bilan Telegram chatiga o'tadi.
  - ℹ️ Botga ma'lumot qo'shish — Tadbirkor/Deklarant uchun ma'lumot "post"lari qo'shish va o'chirish
    (ikkala tilda, alohida-alohida). Bitta postga istalgan turdagi va sondagi xabar (matn, rasm,
    video, fayl va h.k.) yuborish mumkin — "✅ Tugatdim" tugmasi bosilgunicha hammasi qabul qilinadi
    va tartibi bilan saqlanadi, keyin foydalanuvchiga xuddi shu ko'rinishda yuboriladi.
- **PostgreSQL**: barcha ma'lumotlar (`users`, `form_fields`, `form_field_translations`,
  `user_answers`, `channels`, `broadcasts`) bazada saqlanadi, sxema birinchi ishga tushirishda
  avtomatik yaratiladi (`sql/schema.sql`).

## Loyihaning tuzilishi

```
bot/
  main.py              # kirish nuqtasi (polling)
  config.py            # .env dan sozlamalar
  database.py          # barcha SQL so'rovlar (asyncpg)
  texts.py             # uz/ru matnlar
  keyboards.py         # reply/inline klaviaturalar
  states.py            # FSM holatlari
  middlewares.py       # IsAdmin filtri
  handlers/
    user.py            # /start, til, rol, forma, kontakt
    admin_menu.py       # /admin asosiy menyu
    admin_stats.py      # statistika
    admin_broadcast.py  # xabarlar (qo'shish/o'chirish/yuborish)
    admin_channel.py    # kanal ulash/o'chirish
    admin_fields.py     # forma savollarini boshqarish
sql/schema.sql          # PostgreSQL sxema
requirements.txt
.env.example
```

## O'rnatish

### 1) Botni yaratish
[@BotFather](https://t.me/BotFather) orqali yangi bot yarating va tokenni oling.

### 2) PostgreSQL'ni mahalliy o'rnatish

Kompyuteringizda PostgreSQL server o'rnatilgan bo'lishi kerak (Docker ishlatilmaydi).
Bot uchun alohida baza va foydalanuvchi yarating:

```bash
sudo -u postgres psql -c "CREATE USER bot_user WITH PASSWORD 'bot_pass';"
sudo -u postgres psql -c "CREATE DATABASE bismuth_bot OWNER bot_user;"
```

Windows'da PostgreSQL o'rnatilgan bo'lsa, xuddi shu buyruqlarni `psql` orqali (pgAdmin yoki
Command Prompt'dan `psql -U postgres`) bajarishingiz mumkin.

Jadvallarning o'zi bot birinchi marta ishga tushganda `sql/schema.sql` asosida avtomatik yaratiladi
— qo'lda migratsiya kerak emas.

### 3) `.env` faylini tayyorlang

`.env` fayli allaqachon tayyorlangan (`BOT_TOKEN` va standart `DATABASE_URL` bilan). Faqat
`ADMIN_IDS` ni to'ldiring — `/admin` ishlata oladigan Telegram user ID'lar (vergul bilan ajratib,
bir nechta bo'lishi mumkin). O'z ID'ingizni bilish uchun [@userinfobot](https://t.me/userinfobot)
ga yozing.

Agar PostgreSQL'ni boshqa user/parol/baza nomi yoki boshqa host bilan o'rnatgan bo'lsangiz,
`.env` dagi `DATABASE_URL` ni ham shunga moslang.

### 4) Botni ishga tushirish

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m bot.main
```

### 5) Serverga deploy qilish (systemd bilan)

Bot doim ishlab tursin va server qayta yonganda o'zi qayta ishga tushsin desangiz, `systemd`
service sifatida o'rnating. Bularning barchasi **server**da (SSH orqali) bajariladi.

**1. Loyihani serverga ko'chiring** (masalan `/opt/bismuth_platform_bot`ga):

```bash
sudo mkdir -p /opt/bismuth_platform_bot
sudo chown $USER:$USER /opt/bismuth_platform_bot
# lokal kompyuterdan:
rsync -av --exclude venv --exclude .git ./ user@server:/opt/bismuth_platform_bot/
# yoki serverda: git clone <repo> /opt/bismuth_platform_bot
```

**2. Botni ishlatadigan alohida user yarating** (root bilan ishga tushirmaslik uchun):

```bash
sudo useradd --system --home /opt/bismuth_platform_bot --shell /usr/sbin/nologin bismuth
sudo chown -R bismuth:bismuth /opt/bismuth_platform_bot
```

**3. Venv va kutubxonalarni serverda o'rnating:**

```bash
cd /opt/bismuth_platform_bot
sudo -u bismuth python3 -m venv venv
sudo -u bismuth venv/bin/pip install -r requirements.txt
```

**4. `.env` faylini serverda tekshiring/to'ldiring** (`BOT_TOKEN`, `ADMIN_IDS`, `DATABASE_URL`
— yuqoridagi 3-qadamdagi kabi), keyin ruxsatlarni tor qiling:

```bash
sudo chown bismuth:bismuth /opt/bismuth_platform_bot/.env
sudo chmod 600 /opt/bismuth_platform_bot/.env
```

**5. systemd service faylini o'rnating.** Loyihada tayyor shablon bor: `deploy/bismuth-bot.service`.
Uni ko'chiring va kerak bo'lsa `User=`/`WorkingDirectory=` qatorlarini moslang:

```bash
sudo cp deploy/bismuth-bot.service /etc/systemd/system/bismuth-bot.service
sudo systemctl daemon-reload
sudo systemctl enable bismuth-bot
sudo systemctl start bismuth-bot
```

**6. Holatini va loglarni tekshiring:**

```bash
sudo systemctl status bismuth-bot
sudo journalctl -u bismuth-bot -f          # loglarni real vaqtda kuzatish
```

**Foydali buyruqlar keyinchalik:**

```bash
sudo systemctl restart bismuth-bot   # kod/`.env` o'zgargandan keyin qayta ishga tushirish
sudo systemctl stop bismuth-bot      # to'xtatish
sudo systemctl disable bismuth-bot   # server yonganda avtomatik ishga tushmasin desangiz
```

Kodni yangilagandan keyin har doim `sudo systemctl restart bismuth-bot` qiling — schema
o'zgarishlari (agar bo'lsa) bot qayta ishga tushganda avtomatik qo'llanadi.

## Foydalanish

1. Botga `/start` yuboring → tilni tanlang (inline tugma) → "Siz kimsiz?" da Tadbirkor yoki
   Deklarantni tanlang (yonma-yon tugmalar). Bu birinchi marta kirgan foydalanuvchi bo'lsa,
   "🆕 Yangi a'zolar kanali"ga xabar ketadi.
2. Admin oldindan `/admin → ℹ️ Botga ma'lumot qo'shish` orqali post qo'shgan bo'lsa, postdagi barcha
   xabarlar tartibi bilan ko'rsatiladi (savol-javob emas, faqat ma'lumot).
3. 10 soniyadan so'ng "📞 Telefon raqamni yuborish" tugmasi chiqadi. Foydalanuvchi tugmani bosishi
   yoki raqamni oddiy matn qilib yozib yuborishi mumkin — ikkalasida ham ma'lumot
   "📥 Murojaatlar kanali"ga yuboriladi.

### Kanal ulash

Ikkita mustaqil kanal bor: **📥 Murojaatlar kanali** (telefon qoldirganlar) va
**🆕 Yangi a'zolar kanali** (botga birinchi marta kirganlar). Har biri alohida ulanadi:

1. Botni kerakli kanalga **administrator** qilib qo'shing.
2. `/admin → 📡 Kanal` → kerakli kanal turini tanlang → `➕ Kanal qo'shish`.
3. O'sha kanaldagi istalgan xabarni botga **forward** qiling — bot avtomatik tekshirib, kanalni saqlaydi.

Ikkala kanaldagi xabarda foydalanuvchi ismi bosiladigan havola sifatida chiqadi — bosilganda
o'sha kishi bilan to'g'ridan-to'g'ri Telegram chatiga o'tiladi.

### Xabar (broadcast) yuborish

`/admin → 📢 Xabar yuborish → ➕ Yangi xabar` — matn yuboring, u qoralama sifatida saqlanadi.
Ro'yxatdan xabarni tanlab, "📤 Yuborish" tugmasi bilan barcha foydalanuvchilarga yuboring.

## Eslatmalar

- FSM holatlari xotirada (`MemoryStorage`) saqlanadi — bot qayta ishga tushsa, forma to'ldirish
  jarayonidagi foydalanuvchilar `/start` dan qayta boshlashi kerak. Agar bu muhim bo'lsa,
  `bot/main.py` da `MemoryStorage()` o'rniga `RedisStorage` ishlatish mumkin (`aiogram` qo'llab-quvvatlaydi).
- Xabar yuborishda Telegram rate-limit'lariga tushmaslik uchun har xabar orasida kichik kechikish bor;
  juda katta foydalanuvchi bazasi uchun `admin_broadcast.py` dagi throttling qiymatini sozlang.
