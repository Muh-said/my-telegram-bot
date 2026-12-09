# Sartaroshxona bron boti (Telegram)

Uch tilda ishlaydi: O'zbek, Русский, English. Uch rol bor:

- **Foydalanuvchi** — tilni tanlaydi, tuman/manzil bo'yicha sartaroshxonani topadi, xizmat turi va kelasi 7 kundagi bo'sh kun/vaqtdan bron yuboradi, «Hamma bronlar»da holatini ko'radi.
- **Admin** (sartaroshxona egasi) — o'ziga biriktirilgan joy uchun yangi bronlarni **Qabul qilish** yoki **Rad etish**.
- **Bosh admin** — `.env`dagi `SUPER_ADMIN_IDS` ro'yxatida. Yangi sartaroshxona qo'shadi/o'chiradi va hamkor admin tayinlaydi/o'chiradi.

## Ishga tushirish

1. Python 3.10+ o'rnating.
2. Telegram'da [@BotFather](https://t.me/BotFather) orqali bot yarating va tokenni `barber_bot/.env` dagi `BOT_TOKEN=` ga yozing.
3. O'zingizning Telegram ID raqamingizni [@userinfobot](https://t.me/userinfobot) dan bilib, `SUPER_ADMIN_IDS=` ga yozing.
4. Kutubxonalarni o'rnating:
   ```bash
   pip install -r barber_bot/requirements.txt
   ```
5. Botni ishga tushiring:
   ```bash
   cd barber_bot
   python -m bot
   ```
   Birinchi ishga tushirishda `barber.db` (SQLite) avtomatik yaratiladi.

## Birinchi sozlash (bosh admin)

1. Botga `/start` yuboring, tilni tanlang.
2. **👑 Bosh admin paneli** → **➕ Sartaroshxona qo'shish**: nomi, manzili (yoki Google Maps havolasi), tumani, ish boshlash/tugash soati va ixtiyoriy joylashuvni yuboring.
3. **🤝 Hamkor qo'shish**: hamkor bo'ladigan odamning Telegram ID raqamini yozing, so'ng sartaroshxonani tanlang. Hamkor avval botga `/start` bosgan bo'lishi kerak, aks holda unga xabar yetib bormaydi.

## Bron oqimi

- **✂️ Sartaroshxona** → tuman yoki manzil nomi kiritiladi (kirill/lotin o'zbekcha va ruscha nomlar normalizatsiya qilinadi; kerak bo'lsa `GROQ_API_KEY` orqali aniqlashtiriladi).
- Topilgan sartaroshxonalar ro'yxatidan joy tanlanadi (xarita koordinatasi yoki URL bo'lsa **📍 Google Maps** tugmasi chiqadi).
- Xizmat turi tanlanadi: Soch (45 daqiqa), Soqol (30 daqiqa), Soch + soqol (1 soat 15 daqiqa).
- Kelasi 7 kun ichidagi bo'sh kun → vaqt tugmalari. Vaqt tanlanganda bron **pending** holatida adminga boradi.
- Admin **✅ Qabul qilish** yoki **❌ Rad etish** bosadi, foydalanuvchiga xabar ketadi.
- Tasdiqlangan bron uchun boshlanishidan 10 daqiqa oldin eslatma yuboriladi.

## Render Free cheklovi

Render Free Web Service uzoq vaqt so'rov bo'lmasa uxlab qolishi mumkin. Servis uxlaganida Telegram bot va eslatma tekshiruvchisi ham ishlamaydi, shuning uchun eslatma o'z vaqtida yetib borishi kafolatlanmaydi. Eslatmalarni barqaror ishlatish uchun pullik, uxlamaydigan servisdan foydalaning yoki servisni tashqi uptime-monitor bilan muntazam uyg'oq saqlang.

## Sozlamalar (`.env`)

| Kalit | Ma'nosi | Standart |
|---|---|---|
| `BOT_TOKEN` | BotFather tokeni | — |
| `SUPER_ADMIN_IDS` | Bosh adminlar ID (vergul bilan) | — |
| `GROQ_API_KEY` | Tuman nomini AI orqali aniqlash (ixtiyoriy) | — |
| `GROQ_MODEL` | Groq modeli | `openai/gpt-oss-20b` |
| `DATABASE_URL` | Ma'lumotlar bazasi | `sqlite+aiosqlite:///barber.db` |
| `TIMEZONE` | Vaqt zonasi | `Asia/Tashkent` |
| `SLOT_MINUTES` | Bo'sh vaqtlar qadami (daqiqa) | `30` |
| `BOOKING_DAYS_AHEAD` | Necha kun oldin bron qilish mumkin | `60` |

## Loyiha tuzilishi

```text
barber_bot/
  bot/
    app.py            — ishga tushirish, process lock, routerlar tartibi
    config.py         — .env sozlamalari va validatsiya
    models.py         — users, shops, bookings jadvallari
    db.py             — DB ulanishi va SQLite pragmalari
    i18n.py           — uz / ru / en matnlari
    callbacks.py      — inline tugma ma'lumotlari
    keyboards.py      — klaviaturalar va havolalar
    filters.py        — menyu tugmasi va rol filtrlari
    states.py         — FSM holatlari
    services.py       — qidiruv, bo'sh vaqtlar, bron yaratish, xabar yuborish
    middlewares.py    — har update uchun foydalanuvchi va DB sessiyasi
    handlers/
      start.py        — /start, til tanlash
      menu.py         — asosiy menyu tugmalari, admin/bosh admin panel
      user.py         — bron oqimi
      admin.py        — qabul/rad etish
      superadmin.py   — sartaroshxona va hamkor boshqaruvi
```
