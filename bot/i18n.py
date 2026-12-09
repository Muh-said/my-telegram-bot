from typing import Any


LANGS = ("uz", "ru", "en")
DEFAULT_LANG = "uz"
LANG_NAMES = {"uz": "🇺🇿 O'zbekcha", "ru": "🇷🇺 Русский", "en": "🇬🇧 English"}

CHOOSE_LANG = "🌐 Tilni tanlang / Выберите язык / Choose language:"

T: dict[str, dict[str, str]] = {
    "uz": {
        "choose_lang": CHOOSE_LANG,
        "lang_saved": "✅ Til saqlandi.",
        "welcome": "{greeting}, {name}! Quyidagi menyudan kerakli bo'limni tanlang.",
        "welcome_nameless": "{greeting}! Quyidagi menyudan kerakli bo'limni tanlang.",
        "greeting_morning": "Xayrli tong",
        "greeting_day": "Xayrli kun",
        "greeting_evening": "Xayrli kech",
        "main_menu": "🏠 Asosiy menyu:",
        "btn_all_bookings": "📅 Hamma bronlar",
        "btn_instructions": "📘 Bron yo'riqnomasi",
        "btn_barber_booking": "✂️ Sartaroshxona bron qilish",
        "btn_barber_booking_admin": "✂️ Boshqa sartaroshxona bron qilish",
        "btn_admin_panel": "🛠 Admin panel",
        "btn_partner_bookings": "📅 Bronlar tarixi",
        "btn_work_schedule_edit": "🕒 Ish jadvalini o'zgartirish",
        "btn_closed_day_admin": "🚫 Ishga chiqmaydigan kun",
        "btn_history_today": "Bugungi bronlar",
        "btn_history_week": "Hafta bronlari",
        "btn_history_month": "Oy bronlari",
        "booking_history_choose": "Qaysi davr bronlarini ko'rmoqchisiz?",
        "booking_history_choose_shop": "Bronlar tarixini ko'rish uchun sartaroshxonani tanlang:",
        "booking_history_choose_period": "🏪 {shop}\n\nDavrni tanlang:",
        "history_title_today": "📅 Bugungi bronlar:",
        "history_title_week": "📅 Joriy hafta bronlari:",
        "history_title_month": "📅 Joriy oy bronlari:",
        "history_empty": "Bu davr uchun bronlar topilmadi.",
        "schedule_ask_start": "Ish boshlanish soatini tanlang:",
        "schedule_ask_end": "Ish tugash soatini tanlang:",
        "schedule_ask_off_day": "Doimiy dam olish kunini tanlang:",
        "schedule_saved": "✅ Ish jadvali saqlandi:\n🕒 {open}–{close}",
        "closed_day_choose": "Ishga chiqilmaydigan aniq kunni tanlang:",
        "closed_day_saved": "✅ {day} kuni bron qabul qilinmaydi.",
        "admin_no_shop": "Sizga hali sartaroshxona biriktirilmagan.",
        "weekday_mon": "Dushanba",
        "weekday_tue": "Seshanba",
        "weekday_wed": "Chorshanba",
        "weekday_thu": "Payshanba",
        "weekday_fri": "Juma",
        "weekday_sat": "Shanba",
        "weekday_sun": "Yakshanba",
        "btn_superadmin_panel": "👑 Bosh admin paneli",
        "btn_open_maps": "📍 Google Maps",
        "shop_map_link_label": "Google Maps havolasi tugmada",
        "shop_result": "🏪 {name}\n📍 Mahalla/tuman: {district}\n🏠 Manzil: {address}\n🕒 Ish vaqti: {open}–{close}",
        "btn_share_location": "📍 Joylashuvni yuborish",
        "ask_address": "Manzilni kiriting (masalan: Toshkent shahri Olmazor tumani):",
        "address_too_short": "Manzil juda qisqa. Tuman yoki shahar nomini batafsil kiriting.",
        "no_shops_in_district_retry": "Kechirasiz, bu tumanda hozir sartaroshxona yo'q. Iltimos, boshqa tuman nomini kiriting:",
        "no_shops_at_all_retry": "Hozircha bu xizmat uchun faol joy yo'q. Boshqa tuman yoki shahar nomini kiriting:",
        "shops_found": "Topilgan sartaroshxonalar:",
        "choose_day": "🗓 Kelasi 7 kundan bo'sh kunni tanlang:",
        "choose_time": "⏰ {day}:",
        "choose_service": "Xizmat turini tanlang:",
        "service_hair": "✂️ Soch — 45 daqiqa",
        "service_beard": "🧔 Soqol — 30 daqiqa",
        "service_hair_beard": "✂️🧔 Soch + soqol — 1 soat 15 daqiqa",
        "no_free_days": "Kelasi 7 kun ichida bo'sh kun yo'q.",
        "no_free_slots": "Bu kunda bo'sh vaqt qolmagan.",
        "slot_taken": "Afsuski, bu vaqt allaqachon band. Boshqa vaqtni tanlang.",
        "session_expired": "Bu bron jarayoni eskirgan. Iltimos, menyudan «✂️ Boshqa sartaroshxona bron qilish»ni qaytadan tanlang.",
        "invalid_action": "Noto'g'ri amal. Qaytadan urinib ko'ring.",
        "booking_created": "✅ Bron yuborildi!\n🏪 {shop}\n📅 {date} ⏰ {time}\nSartaroshxona tasdiqlashini kuting.",
        "booking_reminder": "⏰ Eslatma: {shop}dagi broningiz boshlanishiga 10 daqiqa qoldi.\n📅 {date} ⏰ {time}",
        "my_bookings_title": "📅 Sizning bronlaringiz:",
        "no_bookings": "Sizda hali bronlar yo'q.",
        "status_pending": "⏳ kutilmoqda",
        "status_accepted": "✅ tasdiqlangan",
        "status_rejected": "❌ rad etilgan",
        "instructions_user": (
            "📘 Foydalanuvchi yo'riqnomasi:\n\n"
            "• /start — botni boshlash yoki asosiy menyuni ochish.\n"
            "• /language — tilni almashtirish.\n\n"
            "Bron qilish uchun «Boshqa sartaroshxona bron qilish»ni tanlang, tuman nomini yozing "
            "(O'/Ö, G'/Ğ, Sh/Ş, Ch/Ç eski-yangi yozuvlari va ruscha nom ishlaydi), "
            "so'ng sartaroshxona va xizmatni tanlab, kelasi 7 kun ichidagi bo'sh kun hamda vaqtni belgilang.\n"
            "Bron tasdiqlash uchun adminiga yuboriladi.\n\n"
            "Bron tasdiqlansa, boshlanishidan 10 daqiqa oldin eslatma keladi.\n\n"
            "«Hamma bronlar»da o'z bronlaringiz holatini ko'rasiz."
        ),
        "instructions_admin": (
            "📘 Sartarosh admini yo'riqnomasi:\n\n"
            "• /start — asosiy menyuni ochish; /language — tilni almashtirish.\n"
            "• «Bronlar tarixi» ichidan bugungi, haftalik yoki oylik bronlarni ko'ring.\n"
            "• «Ish jadvali» — ish boshlanish va tugash vaqtini, doimiy dam olish kunini sozlang.\n"
            "• «Ishlamaydigan kun» — muayyan dam olish kunini tanlang.\n"
            "• «Boshqa sartaroshxona bron qilish» va «Hamma bronlar» orqali o'zingiz bron qilib, "
            "bronlaringiz holatini ko'rishingiz mumkin."
        ),
        "instructions_superadmin": (
            "📘 Bosh admin yo'riqnomasi:\n\n"
            "• /start — asosiy menyuni ochish; /language — tilni almashtirish.\n"
            "• «Bronlar tarixi» — barcha foydalanuvchilarning bronlari va holatlari; "
            "kutilayotgan bronlarni qabul qilish yoki rad etish mumkin.\n"
            "• «Admin panel» — kutilayotgan bronlar va mijozlar ro'yxati.\n"
            "• «Bosh admin paneli» — sartaroshxona qo'shish, hamkor tayinlash "
            "yoki o'chirish.\n"
            "• «Hamma bronlar» faqat o'zingiz yuborgan bronlarni ko'rsatadi."
        ),
        "booking_accepted_user": "✅ Broningiz tasdiqlandi!\n🏪 {shop}\n📅 {date} ⏰ {time}",
        "booking_rejected_user": "❌ Afsuski, broningiz rad etildi.\n🏪 {shop}\n📅 {date} ⏰ {time}\nBoshqa vaqtni tanlab ko'ring.",
        "admin_new_booking": "🆕 Yangi bron #{id}\n👤 {customer}\n🏪 {shop}\n📅 {date} ⏰ {time}",
        "admin_booking_accepted": "✅ Bron qabul qilindi: #{id}\n👤 {customer}\n🏪 {shop}\n📅 {date} ⏰ {time}",
        "admin_booking_rejected": "❌ Bron qabul qilinmadi: #{id}\n👤 {customer}\n🏪 {shop}\n📅 {date} ⏰ {time}",
        "btn_accept": "✅ Qabul qilish",
        "btn_reject": "❌ Rad etish",
        "admin_no_pending": "Hozircha yangi bronlar yo'q.",
        "admin_all_bookings_empty": "Hozircha foydalanuvchilar bron yuborishmagan.",
        "admin_users_title": "👥 Mijozlar va Telegram IDlari:",
        "admin_users_empty": "Hozircha mijozlar ro'yxati bo'sh.",
        "decided_ok": "✅ Qabul qilindi",
        "decided_no": "❌ Rad etildi",
        "already_decided": "Bu bron allaqachon ko'rib chiqilgan.",
        "not_allowed": "⛔ Sizda ruxsat yo'q.",
        "shop_not_found": "Sartaroshxona topilmadi.",
        "sa_menu": "👑 Bosh admin paneli:",
        "btn_sa_add_shop": "➕ Sartaroshxona qo'shish",
        "btn_sa_remove_shop": "🗑 Sartaroshxonani o'chirish",
        "btn_sa_assign": "🤝 Hamkor qo'shish",
        "btn_sa_remove_partner": "➖ Hamkor o'chirish",
        "sa_remove_choose_shop": "Hamkor qaysi joyda faol?",
        "sa_remove_no_partners": "Bu joyda hamkor topilmadi.",
        "partner_manage_list": "Hamkorni tanlang:",
        "partner_remove_empty": "Bu joyda o'chirish uchun hamkor yo'q.",
        "sa_partner_inspect": "👤 Hamkor ma'lumotlari:\n\n1️⃣ Ism: {name}\n2️⃣ ID: {uid}\n3️⃣ Joy: {shop}\n4️⃣ Turi: {category}",
        "sa_partner_removed": "✅ Hamkor o'chirildi: {name} (ID {uid})",
        "partner_action_delete": "🗑 O'chirish",
        "sa_ask_name": "Joy nomini kiriting:",
        "btn_cat_barber": "✂️ Sartaroshxona",
        "sa_ask_address": "To'liq manzilni kiriting (mahalla, ko'cha, uy raqami):",
        "sa_ask_district": "Mahalla yoki tuman nomini kiriting (masalan: Olmazor tumani, Hamid Olimjon mahallasi):",
        "sa_ask_open_hour": "Ish boshlash soatini tanlang:",
        "sa_ask_close_hour": "Ish tugash soatini tanlang (boshlash vaqtidan keyin):",
        "sa_bad_hour": "Soatni faqat raqam bilan kiriting.",
        "sa_close_after_open": "Tugash vaqti boshlash vaqtidan keyin bo'lishi kerak.",
        "sa_ask_location": "Xaritada manzil ko'rsatish usulini tanlang:",
        "btn_send_maps_link": "🔗 Google Maps havolasini yuborish",
        "sa_ask_maps_url": "Google Maps havolasini yuboring (masalan, maps.app.goo.gl yoki google.com/maps):",
        "sa_bad_maps_url": "Google Maps havolasi noto'g'ri. To'g'ri link yuboring yoki joylashuvni ulashing.",
        "btn_skip": "⏭ O'tkazib yuborish",
        "sa_shop_added": "✅ Joy qo'shildi: {name} (ID {id})",
        "sa_choose_shop_delete": "O'chirmoqchi bo'lgan sartaroshxonani tanlang:",
        "sa_confirm_shop_delete": "«{name}» sartaroshxonasini faoliyatdan chiqarasizmi? Eski bronlar tarixi saqlanadi, unga biriktirilgan admin ham ajratiladi.",
        "btn_confirm_shop_delete": "Ha, o'chirish",
        "btn_cancel_shop_delete": "Bekor qilish",
        "sa_shop_deleted": "✅ «{name}» faoliyatdan chiqarildi. Eski bronlar tarixi saqlandi.",
        "sa_shop_delete_cancelled": "O'chirish bekor qilindi.",
        "sa_ask_admin_id": "Hamkor bo'ladigan foydalanuvchining Telegram ID raqamini yuboring:",
        "sa_bad_id": "Noto'g'ri ID. Musbat raqam yuboring.",
        "sa_no_shops": "Avval sartaroshxona qo'shing.",
        "sa_choose_shop": "Bu hamkor qaysi joyga biriktirilsin?",
        "sa_admin_assigned": "✅ Hamkor qo'shildi: ID {uid} → {shop}",
        "sa_admin_welcome": "🎉 Siz «{shop}» sartaroshxonasi admini etib tayinlandingiz. /start bosing.",
        "sa_admin_welcome_failed": "⚠️ Hamkor hali botga /start bosmagani uchun unga xabar yuborilmadi.",
        "use_menu": "Bu xabarni tushunmadim. Xohlagan bo'limni menyudan davom ettiring.",
    },
    "ru": {
        "choose_lang": CHOOSE_LANG,
        "lang_saved": "✅ Язык сохранён.",
        "welcome": "{greeting}, {name}! Выберите раздел в меню.",
        "welcome_nameless": "{greeting}! Выберите раздел в меню.",
        "greeting_morning": "Доброе утро",
        "greeting_day": "Добрый день",
        "greeting_evening": "Добрый вечер",
        "main_menu": "🏠 Главное меню:",
        "btn_all_bookings": "📅 Все брони",
        "btn_instructions": "📘 Инструкция по бронированию",
        "btn_barber_booking": "✂️ Забронировать в барбершопе",
        "btn_barber_booking_admin": "✂️ Забронировать в другом барбершопе",
        "btn_admin_panel": "🛠 Панель админа",
        "btn_partner_bookings": "📅 Брони",
        "btn_work_schedule_edit": "🕒 Изменить график работы",
        "btn_closed_day_admin": "🚫 День отсутствия на работе",
        "btn_history_today": "Брони за сегодня",
        "btn_history_week": "Брони за неделю",
        "btn_history_month": "Брони за месяц",
        "booking_history_choose": "За какой период показать брони?",
        "booking_history_choose_shop": "Выберите барбершоп для просмотра истории броней:",
        "booking_history_choose_period": "🏪 {shop}\n\nВыберите период:",
        "history_title_today": "📅 Брони за сегодня:",
        "history_title_week": "📅 Брони за текущую неделю:",
        "history_title_month": "📅 Брони за текущий месяц:",
        "history_empty": "Брони за этот период не найдены.",
        "schedule_ask_start": "Выберите время начала работы:",
        "schedule_ask_end": "Выберите время окончания работы:",
        "schedule_ask_off_day": "Выберите постоянный выходной день:",
        "schedule_saved": "✅ График работы сохранён:\n🕒 {open}–{close}",
        "closed_day_choose": "Выберите конкретный нерабочий день:",
        "closed_day_saved": "✅ На {day} бронирование будет закрыто.",
        "admin_no_shop": "Вам ещё не назначен барбершоп.",
        "weekday_mon": "Понедельник",
        "weekday_tue": "Вторник",
        "weekday_wed": "Среда",
        "weekday_thu": "Четверг",
        "weekday_fri": "Пятница",
        "weekday_sat": "Суббота",
        "weekday_sun": "Воскресенье",
        "btn_superadmin_panel": "👑 Панель главного админа",
        "btn_open_maps": "📍 Google Maps",
        "shop_map_link_label": "Ссылка Google Maps на кнопке",
        "shop_result": "🏪 {name}\n📍 Махалля/район: {district}\n🏠 Адрес: {address}\n🕒 Часы работы: {open}–{close}",
        "btn_share_location": "📍 Отправить геопозицию",
        "ask_address": "Введите адрес (например: Ташкент, Олмазорский район):",
        "address_too_short": "Адрес слишком короткий. Укажите район или название города подробнее.",
        "no_shops_in_district_retry": "К сожалению, в этом районе пока нет заведений. Введите другой район:",
        "no_shops_at_all_retry": "Пока нет активных заведений этой услуги. Введите другой район или город:",
        "shops_found": "Найденные заведения:",
        "choose_day": "🗓 Выберите свободный день на ближайшие 7 дней:",
        "choose_time": "⏰ {day}:",
        "choose_service": "Выберите услугу:",
        "service_hair": "✂️ Стрижка — 45 минут",
        "service_beard": "🧔 Борода — 30 минут",
        "service_hair_beard": "✂️🧔 Стрижка + борода — 1 час 15 минут",
        "no_free_days": "В ближайшие 7 дней нет свободных дней.",
        "no_free_slots": "На этот день свободного времени нет.",
        "slot_taken": "К сожалению, это время уже занято. Выберите другое.",
        "session_expired": "Этот процесс бронирования устарел. Пожалуйста, выберите «✂️ Забронировать в барбершопе» заново в меню.",
        "invalid_action": "Недопустимое действие. Попробуйте ещё раз.",
        "booking_created": "✅ Бронь отправлена!\n🏪 {shop}\n📅 {date} ⏰ {time}\nОжидайте подтверждения барбершопа.",
        "booking_reminder": "⏰ Напоминание: до начала вашей записи в {shop} осталось 10 минут.\n📅 {date} ⏰ {time}",
        "my_bookings_title": "📅 Ваши брони:",
        "no_bookings": "У вас пока нет броней.",
        "status_pending": "⏳ ожидает",
        "status_accepted": "✅ подтверждена",
        "status_rejected": "❌ отклонена",
        "instructions_user": (
            "📘 Инструкция для пользователя:\n\n"
            "• /start — запустить бота или открыть главное меню.\n"
            "• /language — изменить язык.\n\n"
            "Для бронирования выберите «Забронировать в барбершопе», введите район "
            "(подходят старые/новые узбекские буквы и русское название), "
            "затем выберите барбершоп и услугу, а после — свободный день и время в ближайшие 7 дней.\n"
            "Бронь отправится админу на подтверждение.\n\n"
            "После подтверждения напоминание придёт за 10 минут до начала.\n\n"
            "«Все брони» показывает ваши бронирования и их статус."
        ),
        "instructions_admin": (
            "📘 Инструкция для админа барбершопа:\n\n"
            "• /start — открыть главное меню; /language — изменить язык.\n"
            "• «Брони» — брони за сегодня, неделю или месяц вашего филиала.\n"
            "• «График работы» — настройте время начала и окончания и постоянный выходной.\n"
            "• «Выходной день» — выберите конкретный нерабочий день.\n"
            "• «Забронировать в барбершопе» и «Все брони» — бронирование для себя и просмотр "
            "своих броней."
        ),
        "instructions_superadmin": (
            "📘 Инструкция для главного админа:\n\n"
            "• /start — открыть главное меню; /language — изменить язык.\n"
            "• «Брони» — брони всех пользователей и их статусы; ожидающие "
            "брони можно принять или отклонить.\n"
            "• «Панель админа» — ожидающие брони и список клиентов.\n"
            "• «Панель главного админа» — добавить барбершоп, назначить "
            "или удалить партнёра.\n"
            "• «Все брони» показывает только ваши собственные бронирования."
        ),
        "booking_accepted_user": "✅ Ваша бронь подтверждена!\n🏪 {shop}\n📅 {date} ⏰ {time}",
        "booking_rejected_user": "❌ К сожалению, ваша бронь отклонена.\n🏪 {shop}\n📅 {date} ⏰ {time}\nПопробуйте выбрать другое время.",
        "admin_new_booking": "🆕 Новая бронь #{id}\n👤 {customer}\n🏪 {shop}\n📅 {date} ⏰ {time}",
        "admin_booking_accepted": "✅ Бронь принята: #{id}\n👤 {customer}\n🏪 {shop}\n📅 {date} ⏰ {time}",
        "admin_booking_rejected": "❌ Бронь не принята: #{id}\n👤 {customer}\n🏪 {shop}\n📅 {date} ⏰ {time}",
        "btn_accept": "✅ Принять",
        "btn_reject": "❌ Отклонить",
        "admin_no_pending": "Новых броней пока нет.",
        "admin_all_bookings_empty": "Пользователи пока не отправляли брони.",
        "admin_users_title": "👥 Клиенты и их Telegram ID:",
        "admin_users_empty": "Список клиентов пока пуст.",
        "decided_ok": "✅ Принято",
        "decided_no": "❌ Отклонено",
        "already_decided": "Эта бронь уже обработана.",
        "not_allowed": "⛔ У вас нет доступа.",
        "shop_not_found": "Заведение не найдено.",
        "sa_menu": "👑 Панель главного админа:",
        "btn_sa_add_shop": "➕ Добавить барбершоп",
        "btn_sa_remove_shop": "🗑 Удалить барбершоп",
        "btn_sa_assign": "🤝 Добавить партнёра",
        "btn_sa_remove_partner": "➖ Удалить партнёра",
        "sa_remove_choose_shop": "В каком заведении работает партнёр?",
        "sa_remove_no_partners": "В этом заведении партнёры не найдены.",
        "partner_manage_list": "Выберите партнёра:",
        "partner_remove_empty": "В этом заведении нет партнёров для удаления.",
        "sa_partner_inspect": "👤 Данные партнёра:\n\n1️⃣ Имя: {name}\n2️⃣ ID: {uid}\n3️⃣ Заведение: {shop}\n4️⃣ Тип: {category}",
        "sa_partner_removed": "✅ Партнёр удалён: {name} (ID {uid})",
        "partner_action_delete": "🗑 Удалить",
        "sa_ask_name": "Введите название барбершопа:",
        "btn_cat_barber": "✂️ Барбершоп",
        "sa_ask_address": "Введите точный адрес (район, улица, номер дома):",
        "sa_ask_district": "Введите махалля или район (например: Олмазорский район):",
        "sa_ask_open_hour": "Выберите время начала работы кнопкой:",
        "sa_ask_close_hour": "Выберите время окончания (позже времени начала):",
        "sa_bad_hour": "Введите час только цифрой.",
        "sa_close_after_open": "Время окончания должно быть позже времени начала.",
        "sa_ask_location": "Выберите, как указать место на карте:",
        "btn_send_maps_link": "🔗 Отправить ссылку Google Maps",
        "sa_ask_maps_url": "Отправьте ссылку Google Maps (например, maps.app.goo.gl или google.com/maps):",
        "sa_bad_maps_url": "Некорректная ссылка Google Maps. Отправьте правильную ссылку или поделитесь геопозицией.",
        "btn_skip": "⏭ Пропустить",
        "sa_shop_added": "✅ Добавлено: {name} (ID {id})",
        "sa_choose_shop_delete": "Выберите барбершоп для удаления:",
        "sa_confirm_shop_delete": "Отключить барбершоп «{name}»? История старых броней сохранится, привязанный админ будет отвязан.",
        "btn_confirm_shop_delete": "Да, отключить",
        "btn_cancel_shop_delete": "Отмена",
        "sa_shop_deleted": "✅ Барбершоп «{name}» отключён. История броней сохранена.",
        "sa_shop_delete_cancelled": "Удаление отменено.",
        "sa_ask_admin_id": "Отправьте Telegram ID пользователя, которого нужно добавить партнёром:",
        "sa_bad_id": "Некорректный ID. Отправьте положительное число.",
        "sa_no_shops": "Сначала добавьте барбершоп.",
        "sa_choose_shop": "К какому заведению привязать партнёра?",
        "sa_admin_assigned": "✅ Партнёр добавлен: ID {uid} → {shop}",
        "sa_admin_welcome": "🎉 Вы назначены админом барбершопа «{shop}». Нажмите /start.",
        "sa_admin_welcome_failed": "⚠️ Партнёр ещё не нажал /start в боте, поэтому уведомление не доставлено.",
        "use_menu": "Я не понял этот ответ. Продолжите с нужным разделом в меню.",
    },
    "en": {
        "choose_lang": CHOOSE_LANG,
        "lang_saved": "✅ Language saved.",
        "welcome": "{greeting}, {name}! Choose a section from the menu.",
        "welcome_nameless": "{greeting}! Choose a section from the menu.",
        "greeting_morning": "Good morning",
        "greeting_day": "Good afternoon",
        "greeting_evening": "Good evening",
        "main_menu": "🏠 Main menu:",
        "btn_all_bookings": "📅 All bookings",
        "btn_instructions": "📘 Booking guide",
        "btn_barber_booking": "✂️ Book at a barbershop",
        "btn_barber_booking_admin": "✂️ Book at another barbershop",
        "btn_admin_panel": "🛠 Admin panel",
        "btn_partner_bookings": "📅 Bookings",
        "btn_work_schedule_edit": "🕒 Edit work schedule",
        "btn_closed_day_admin": "🚫 Day off from work",
        "btn_history_today": "Today's bookings",
        "btn_history_week": "Weekly bookings",
        "btn_history_month": "Monthly bookings",
        "booking_history_choose": "Which booking period would you like to view?",
        "booking_history_choose_shop": "Choose a barbershop to view booking history:",
        "booking_history_choose_period": "🏪 {shop}\n\nChoose a period:",
        "history_title_today": "📅 Today's bookings:",
        "history_title_week": "📅 Current week bookings:",
        "history_title_month": "📅 Current month bookings:",
        "history_empty": "No bookings were found for this period.",
        "schedule_ask_start": "Choose the opening time:",
        "schedule_ask_end": "Choose the closing time:",
        "schedule_ask_off_day": "Choose the regular day off:",
        "schedule_saved": "✅ Work schedule saved:\n🕒 {open}–{close}",
        "closed_day_choose": "Choose a specific closed day:",
        "closed_day_saved": "✅ Bookings will be closed on {day}.",
        "admin_no_shop": "No barbershop is assigned to you yet.",
        "weekday_mon": "Monday",
        "weekday_tue": "Tuesday",
        "weekday_wed": "Wednesday",
        "weekday_thu": "Thursday",
        "weekday_fri": "Friday",
        "weekday_sat": "Saturday",
        "weekday_sun": "Sunday",
        "btn_superadmin_panel": "👑 Super admin panel",
        "btn_open_maps": "📍 Google Maps",
        "shop_map_link_label": "Google Maps link is on the button",
        "shop_result": "🏪 {name}\n📍 Mahalla/district: {district}\n🏠 Address: {address}\n🕒 Hours: {open}–{close}",
        "btn_share_location": "📍 Send location",
        "ask_address": "Enter an address (e.g. Tashkent, Olmazor district):",
        "address_too_short": "The address is too short. Enter a district or city name in more detail.",
        "no_shops_in_district_retry": "Sorry, there are no locations in this district yet. Enter another district:",
        "no_shops_at_all_retry": "There are no active locations for this service yet. Enter another district or city:",
        "shops_found": "Found locations:",
        "choose_day": "🗓 Choose an available day in the next 7 days:",
        "choose_time": "⏰ {day}:",
        "choose_service": "Choose a service:",
        "service_hair": "✂️ Haircut — 45 minutes",
        "service_beard": "🧔 Beard — 30 minutes",
        "service_hair_beard": "✂️🧔 Haircut + beard — 1 hour 15 minutes",
        "no_free_days": "No available days in the next 7 days.",
        "no_free_slots": "No free time on this day.",
        "slot_taken": "Sorry, that time was just taken. Please choose another.",
        "session_expired": "This booking session has expired. Please start again from «✂️ Book at a barbershop» in the menu.",
        "invalid_action": "Invalid action. Please try again.",
        "booking_created": "✅ Booking sent!\n🏪 {shop}\n📅 {date} ⏰ {time}\nPlease wait for the shop to confirm.",
        "booking_reminder": "⏰ Reminder: your booking at {shop} starts in 10 minutes.\n📅 {date} ⏰ {time}",
        "my_bookings_title": "📅 Your bookings:",
        "no_bookings": "You have no bookings yet.",
        "status_pending": "⏳ pending",
        "status_accepted": "✅ accepted",
        "status_rejected": "❌ rejected",
        "instructions_user": (
            "📘 User guide:\n\n"
            "• /start — start the bot or reopen the main menu.\n"
            "• /language — change the language.\n\n"
            "To book, choose «Book at a barbershop», enter your district "
            "(old/new Uzbek spelling and Russian names are accepted), then choose "
            "a shop and service, then choose an available day and time in the next 7 days. "
            "The booking goes to the admin "
            "for approval.\n\n"
            "If confirmed, a reminder is sent 10 minutes before it starts.\n\n"
            "«All bookings» shows your bookings and their statuses."
        ),
        "instructions_admin": (
            "📘 Barbershop admin guide:\n\n"
            "• /start — open the main menu; /language — change the language.\n"
            "• «Bookings» — view today's, weekly, or monthly bookings for your shop.\n"
            "• «Work schedule» — set opening and closing hours and a regular day off.\n"
            "• «Closed day» — choose a specific non-working day.\n"
            "• «Book at a barbershop» and «All bookings» let you book for yourself and "
            "review your own bookings."
        ),
        "instructions_superadmin": (
            "📘 Superadmin guide:\n\n"
            "• /start — open the main menu; /language — change the language.\n"
            "• «Bookings» — all users' bookings and statuses; pending bookings "
            "can be accepted or rejected.\n"
            "• «Admin panel» — pending bookings and customer list.\n"
            "• «Super admin panel» — add a barbershop, assign or remove a partner.\n"
            "• «All bookings» shows only your own bookings."
        ),
        "booking_accepted_user": "✅ Your booking is confirmed!\n🏪 {shop}\n📅 {date} ⏰ {time}",
        "booking_rejected_user": "❌ Sorry, your booking was rejected.\n🏪 {shop}\n📅 {date} ⏰ {time}\nPlease try another time.",
        "admin_new_booking": "🆕 New booking #{id}\n👤 {customer}\n🏪 {shop}\n📅 {date} ⏰ {time}",
        "admin_booking_accepted": "✅ Booking accepted: #{id}\n👤 {customer}\n🏪 {shop}\n📅 {date} ⏰ {time}",
        "admin_booking_rejected": "❌ Booking not accepted: #{id}\n👤 {customer}\n🏪 {shop}\n📅 {date} ⏰ {time}",
        "btn_accept": "✅ Accept",
        "btn_reject": "❌ Reject",
        "admin_no_pending": "No new bookings right now.",
        "admin_all_bookings_empty": "No user bookings have been submitted yet.",
        "admin_users_title": "👥 Customers and Telegram IDs:",
        "admin_users_empty": "There are no customers yet.",
        "decided_ok": "✅ Accepted",
        "decided_no": "❌ Rejected",
        "already_decided": "This booking has already been handled.",
        "not_allowed": "⛔ You don't have access.",
        "shop_not_found": "Location not found.",
        "sa_menu": "👑 Super admin panel:",
        "btn_sa_add_shop": "➕ Add barbershop",
        "btn_sa_remove_shop": "🗑 Remove barbershop",
        "btn_sa_assign": "🤝 Add partner",
        "btn_sa_remove_partner": "➖ Remove partner",
        "sa_remove_choose_shop": "Where does the partner work?",
        "sa_remove_no_partners": "No partners were found at this location.",
        "partner_manage_list": "Choose a partner:",
        "partner_remove_empty": "No partners can be removed from this location.",
        "sa_partner_inspect": "👤 Partner details:\n\n1️⃣ Name: {name}\n2️⃣ ID: {uid}\n3️⃣ Place: {shop}\n4️⃣ Type: {category}",
        "sa_partner_removed": "✅ Partner removed: {name} (ID {uid})",
        "partner_action_delete": "🗑 Remove",
        "sa_ask_name": "Enter the barbershop name:",
        "btn_cat_barber": "✂️ Barbershop",
        "sa_ask_address": "Enter the exact address (district, street, house number):",
        "sa_ask_district": "Enter the neighborhood or district (e.g. Olmazor district):",
        "sa_ask_open_hour": "Choose the opening time using a button:",
        "sa_ask_close_hour": "Choose a closing time later than the opening time:",
        "sa_bad_hour": "Enter the hour as digits only.",
        "sa_close_after_open": "Closing time must be later than opening time.",
        "sa_ask_location": "Choose how to add the place to the map:",
        "btn_send_maps_link": "🔗 Send Google Maps link",
        "sa_ask_maps_url": "Send a Google Maps link (for example, maps.app.goo.gl or google.com/maps):",
        "sa_bad_maps_url": "That Google Maps link is invalid. Send a valid link or share the location.",
        "btn_skip": "⏭ Skip",
        "sa_shop_added": "✅ Added: {name} (ID {id})",
        "sa_choose_shop_delete": "Choose the barbershop to remove:",
        "sa_confirm_shop_delete": "Deactivate «{name}»? Existing booking history will be kept and its assigned admin will be unlinked.",
        "btn_confirm_shop_delete": "Yes, deactivate",
        "btn_cancel_shop_delete": "Cancel",
        "sa_shop_deleted": "✅ «{name}» has been deactivated. Booking history was kept.",
        "sa_shop_delete_cancelled": "Removal cancelled.",
        "sa_ask_admin_id": "Send the Telegram ID of the user to add as partner:",
        "sa_bad_id": "Invalid ID. Send a positive number.",
        "sa_no_shops": "Add a barbershop first.",
        "sa_choose_shop": "Which location should this partner be assigned to?",
        "sa_admin_assigned": "✅ Partner added: ID {uid} → {shop}",
        "sa_admin_welcome": "🎉 You were assigned as admin of «{shop}». Press /start.",
        "sa_admin_welcome_failed": "⚠️ The partner hasn't pressed /start in the bot yet, so the message was not delivered.",
        "use_menu": "I couldn't understand that message. Continue from the relevant menu section.",
    },
}


def t(lang: str | None, key: str, **kwargs: Any) -> str:
    code = lang if lang in T else DEFAULT_LANG
    text = T[code].get(key) or T[DEFAULT_LANG].get(key)
    if text is None:
        return f"[Translation missing: {key}]"
    try:
        return text.format(**kwargs) if kwargs else text
    except (KeyError, ValueError):
        return text


def all_variants(key: str) -> set[str]:
    return {T[code][key] for code in LANGS}
