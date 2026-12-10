import ast
import asyncio
import collections
import re
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from unittest.mock import AsyncMock
from zoneinfo import ZoneInfo

import pytest
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.methods import (
    AnswerCallbackQuery,
    DeleteMessage,
    EditMessageText,
    SendMessage,
    TelegramMethod,
)
from aiogram.types import CallbackQuery, Chat, Location, Message, Update
from aiogram.types import User as TgUser
from sqlalchemy import select, text

BOT_ROOT = Path(__file__).resolve().parents[1]
if str(BOT_ROOT) not in sys.path:
    sys.path.insert(0, str(BOT_ROOT))

from bot.callbacks import (
    SACB,
    BookingServiceCB,
    DayCB,
    DecideCB,
    LangCB,
    MonthCB,
    PartnerActionCB,
    SADeleteShopCB,
    SAShopCB,
    ShopCB,
    ShopHourCB,
    TimeCB,
)
from bot.config import Settings, load_settings
from bot.db import init_models, make_session_factory
from bot.filters import ButtonText
from bot.handlers import admin, menu, start, superadmin, user
from bot.i18n import LANGS, T, t
from bot.keyboards import (
    SERVICE_CATALOG,
    booking_history_kb,
    booking_service_kb,
    days_kb,
    decide_kb,
    lang_kb,
    location_or_skip_kb,
    main_menu_kb,
    months_kb,
    partner_remove_list_kb,
    sa_shops_kb,
    shop_delete_confirm_kb,
    shop_hours_kb,
    shop_maps_url,
    shops_list_kb,
    superadmin_kb,
    times_kb,
)
from bot.middlewares import ContextMiddleware
from bot.models import Booking, Shop, User
from bot.services import (
    SERVICE_DURATIONS,
    booking_week_window,
    booking_history_bounds,
    create_booking,
    find_shops_by_address,
    free_slots_range,
    is_http_url,
    is_google_maps_url,
    normalize_district,
    send_due_booking_reminders,
    time_greeting,
    welcome_text,
    working_slots,
)


def make_test_settings(
    db_url: str, super_admin_ids: frozenset[int] = frozenset({9001})
) -> Settings:
    return Settings(
        bot_token="123456:TESTTOKEN",
        super_admin_ids=super_admin_ids,
        database_url=db_url,
        timezone="Asia/Tashkent",
        slot_minutes=30,
        booking_days_ahead=60,
        groq_api_key="",
        groq_model="openai/gpt-oss-20b",
    )


def make_fake_bot():
    class FakeBot(Bot):
        def __init__(self) -> None:
            super().__init__(token="999999:TESTTOKEN")
            self.send_message_mock = AsyncMock()
            self.delete_message_mock = AsyncMock()
            self.answer_callback_query_mock = AsyncMock()
            self.edit_message_text_mock = AsyncMock()

        async def __call__(
            self, method: TelegramMethod, request_timeout: int | None = None
        ):
            if isinstance(method, SendMessage):
                return await self.send_message_mock(
                    method.chat_id, method.text, reply_markup=method.reply_markup
                )
            if isinstance(method, DeleteMessage):
                return await self.delete_message_mock(method.chat_id, method.message_id)
            if isinstance(method, AnswerCallbackQuery):
                return await self.answer_callback_query_mock(
                    method.callback_query_id,
                    text=method.text,
                    show_alert=method.show_alert,
                )
            if isinstance(method, EditMessageText):
                return await self.edit_message_text_mock(
                    chat_id=method.chat_id,
                    message_id=method.message_id,
                    text=method.text,
                    reply_markup=method.reply_markup,
                )
            return True

    return FakeBot()


def make_dispatcher(session_factory, settings: Settings) -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    dp.update.outer_middleware(ContextMiddleware(session_factory, settings))
    dp.include_routers(
        start.router,
        menu.router,
        superadmin.router,
        admin.router,
        user.router,
    )
    return dp


def make_message_update(
    update_id: int, user_id: int, full_name: str, text: str | None = None, location=None
) -> Update:
    tg_user = TgUser(id=user_id, is_bot=False, first_name=full_name)
    chat = Chat(id=user_id, type="private")
    msg = Message(
        message_id=update_id,
        date=datetime.now(),
        chat=chat,
        from_user=tg_user,
        text=text,
        location=location,
    )
    return Update(update_id=update_id, message=msg)


def make_callback_update(
    update_id: int, user_id: int, full_name: str, data: str, text: str = "msg"
) -> Update:
    tg_user = TgUser(id=user_id, is_bot=False, first_name=full_name)
    chat = Chat(id=user_id, type="private")
    msg = Message(
        message_id=update_id,
        date=datetime.now(),
        chat=chat,
        from_user=TgUser(id=999999, is_bot=True, first_name="Bot"),
        text=text,
    )
    cb = CallbackQuery(
        id=f"cb-{update_id}",
        from_user=tg_user,
        chat_instance="inst",
        message=msg,
        data=data,
    )
    return Update(update_id=update_id, callback_query=cb)


# ---------- 1. Static & i18n integrity tests ----------


def test_i18n_keys_complete_unique_and_used():
    tree = ast.parse((BOT_ROOT / "bot" / "i18n.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if not (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "T"
        ):
            continue

        assert isinstance(node.value, ast.Dict)
        for lang_key, lang_dict in zip(node.value.keys, node.value.values):
            assert isinstance(lang_key, ast.Constant) and isinstance(
                lang_key.value, str
            )
            assert isinstance(lang_dict, ast.Dict)
            keys = [
                key.value
                for key in lang_dict.keys
                if isinstance(key, ast.Constant) and isinstance(key.value, str)
            ]
            dupes = [
                key for key, count in collections.Counter(keys).items() if count > 1
            ]
            assert not dupes, f"Duplicate i18n keys in {lang_key.value}: {dupes}"

    all_keys = {lang: set(T[lang]) for lang in LANGS}
    union = set().union(*all_keys.values())
    for lang in LANGS:
        assert all_keys[lang] == union

    for lang in LANGS:
        for key, text in T[lang].items():
            assert "\ufffd" not in text, (
                f"Corrupted replacement character in {lang}.{key}"
            )

    source_blob = "\n".join(
        p.read_text(encoding="utf-8")
        for p in (BOT_ROOT / "bot").rglob("*.py")
        if p.name != "i18n.py"
    )
    for key in union:
        if key.startswith("service_"):
            continue
        assert key in source_blob, f"Unused i18n key: {key}"

    placeholders = {
        k: set(re.findall(r"\{([a-zA-Z0-9_]+)\}", T["uz"][k])) for k in union
    }
    for lang in LANGS:
        for key in union:
            found = set(re.findall(r"\{([a-zA-Z0-9_]+)\}", T[lang][key]))
            assert found == placeholders[key], f"Placeholder mismatch in {lang}.{key}"


def test_time_based_greetings():
    settings = make_test_settings("sqlite+aiosqlite:///:memory:")
    cases = [
        (datetime(2026, 12, 9, 6, 0, 0), "Xayrli tong"),
        (datetime(2026, 12, 9, 8, 0, 59), "Xayrli tong"),
        (datetime(2026, 12, 9, 8, 1, 0), "Xayrli kun"),
        (datetime(2026, 12, 9, 17, 0, 59), "Xayrli kun"),
        (datetime(2026, 12, 9, 17, 1, 0), "Xayrli kech"),
        (datetime(2026, 12, 9, 23, 59, 0), "Xayrli kech"),
        (datetime(2026, 12, 9, 0, 0, 0), "Xayrli kech"),
        (datetime(2026, 12, 9, 5, 59, 59), "Xayrli kech"),
    ]
    for dt, expected in cases:
        assert time_greeting("uz", settings, dt) == expected

    assert welcome_text("uz", "Said", settings, datetime(2026, 12, 9, 7, 0)).startswith(
        "Xayrli tong, Said!"
    )
    assert welcome_text("uz", "", settings, datetime(2026, 12, 9, 12, 0)).startswith(
        "Xayrli kun!"
    )
    assert time_greeting("ru", settings, datetime(2026, 12, 9, 19, 0)) == "Добрый вечер"
    assert time_greeting("en", settings, datetime(2026, 12, 9, 7, 30)) == "Good morning"


def test_booking_history_bounds():
    today = date(2026, 12, 9)
    assert booking_history_bounds(today, "today") == (today, today)
    assert booking_history_bounds(today, "week") == (
        date(2026, 12, 7),
        date(2026, 12, 13),
    )
    assert booking_history_bounds(today, "month") == (
        date(2026, 12, 1),
        date(2026, 12, 31),
    )
    assert booking_history_bounds(today, "invalid") is None


def test_config_validation(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("BOT_TOKEN", "123:abc")
    monkeypatch.setenv("SUPER_ADMIN_IDS", "101, 202")
    monkeypatch.setenv("SLOT_MINUTES", "0")
    with pytest.raises(RuntimeError):
        load_settings()

    monkeypatch.setenv("SLOT_MINUTES", "30")
    monkeypatch.setenv("TIMEZONE", "Invalid/Zone")
    with pytest.raises(RuntimeError):
        load_settings()

    monkeypatch.setenv("TIMEZONE", "Asia/Tashkent")
    monkeypatch.setenv("SUPER_ADMIN_IDS", "0")
    with pytest.raises(RuntimeError):
        load_settings()


# ---------- 2. Keyboards, buttons & link tests ----------


def test_all_keyboards_buttons_and_links():
    assert len(lang_kb().inline_keyboard[0]) == 3

    for role in ("user", "admin", "superadmin"):
        kb = main_menu_kb("uz", role)
        texts = [btn.text for row in kb.keyboard for btn in row]
        if role == "admin":
            assert t("uz", "btn_barber_booking") not in texts
            assert t("uz", "btn_barber_booking_admin") not in texts
        else:
            assert t("uz", "btn_barber_booking") in texts
        assert t("uz", "btn_all_bookings") in texts
        assert t("uz", "btn_instructions") in texts
        if role == "admin":
            assert t("uz", "btn_partner_bookings") in texts
            assert t("uz", "btn_admin_panel") not in texts
        if role == "superadmin":
            assert t("uz", "btn_superadmin_panel") in texts
            assert t("uz", "btn_admin_panel") in texts

    history_kb = booking_history_kb("uz", 1)
    history_texts = [
        button.text for row in history_kb.inline_keyboard for button in row
    ]
    assert history_texts == [
        t("uz", "btn_history_today"),
        t("uz", "btn_history_week"),
        t("uz", "btn_history_month"),
    ]

    location_kb = location_or_skip_kb("uz")
    assert len(location_kb.keyboard) == 2
    assert location_kb.keyboard[0][0].text == t("uz", "btn_send_maps_link")
    assert location_kb.keyboard[1][0].request_location is True
    assert is_google_maps_url("https://maps.app.goo.gl/test") is True
    assert is_google_maps_url("https://www.google.com/maps/place/test") is True
    assert is_google_maps_url("https://google.com.evil.example/maps") is False
    assert is_google_maps_url("https://[invalid") is False
    monday_button = days_kb(1, [date(2026, 12, 7)], "uz").inline_keyboard[0][0]
    assert monday_button.text == f"{t('uz', 'weekday_mon')} 07.12"

    shop_url = Shop(
        id=1,
        name="MapsShop",
        address="https://maps.app.goo.gl/test",
        district="Olmazor",
    )
    shop_coords = Shop(
        id=2,
        name="GeoShop",
        address="Street 1",
        district="Chilonzor",
        latitude=41.3,
        longitude=69.2,
    )
    shop_with_maps_url = Shop(
        id=5,
        name="LinkShop",
        address="Street 2",
        district="Yakkasaroy",
        maps_url="https://maps.app.goo.gl/linkshop",
    )
    shop_bad_url = Shop(id=3, name="BadUrl", address="https://", district="Yunusobod")
    shop_text = Shop(id=4, name="Plain", address="Navoi 12", district="Shayxontohur")

    assert is_http_url(shop_url.address) is True
    assert is_http_url(shop_bad_url.address) is False
    assert "41.3,69.2" in shop_maps_url(shop_coords)
    assert shop_maps_url(shop_url) == "https://maps.app.goo.gl/test"
    assert shop_maps_url(shop_with_maps_url) == "https://maps.app.goo.gl/linkshop"
    assert shop_maps_url(shop_text).startswith("https://www.google.com/maps/search/")

    markup = shops_list_kb([shop_url, shop_coords, shop_bad_url, shop_text, shop_with_maps_url], "uz")
    flat = [btn for row in markup.inline_keyboard for btn in row]
    url_buttons = [btn for btn in flat if btn.url is not None]
    cb_buttons = [btn for btn in flat if btn.callback_data is not None]
    assert len(url_buttons) == 3  # valid legacy URL, coordinates, and maps_url
    assert len(cb_buttons) == 5
    for btn in cb_buttons:
        callback_data = btn.callback_data
        assert callback_data is not None
        assert len(callback_data.encode("utf-8")) <= 64

    svc_kb = booking_service_kb("uz", 1)
    assert len(svc_kb.inline_keyboard) == len(SERVICE_CATALOG)
    for row, (kind, duration, _) in zip(svc_kb.inline_keyboard, SERVICE_CATALOG):
        callback_data = row[0].callback_data
        assert callback_data is not None
        parsed = BookingServiceCB.unpack(callback_data)
        assert parsed.kind == kind and parsed.duration == duration
        assert SERVICE_DURATIONS[kind] == duration

    for btn in [
        *months_kb(1, ["2026-12"]).inline_keyboard[0],
        *days_kb(1, [date(2026, 12, 10)]).inline_keyboard[0],
        *times_kb(1, date(2026, 12, 10), [time(10, 0)]).inline_keyboard[0],
        *decide_kb("uz", 15).inline_keyboard[0],
        *[r[0] for r in superadmin_kb("uz").inline_keyboard],
        *partner_remove_list_kb(
            [User(tg_id=55, full_name="Ali")], "uz"
        ).inline_keyboard[0],
        *sa_shops_kb([shop_url]).inline_keyboard[0],
        *shop_delete_confirm_kb("uz", 1).inline_keyboard[0],
        *shop_hours_kb(0, 24).inline_keyboard[0],
    ]:
        assert btn.callback_data is not None
        assert len(btn.callback_data.encode("utf-8")) <= 64

    # Verify ButtonText filter matches all 3 languages
    f = ButtonText("btn_barber_booking")
    assert all(T[l]["btn_barber_booking"] in f.variants for l in LANGS)


# ---------- 3. Services & race-condition tests ----------


@pytest.mark.asyncio
async def test_init_models_migrates_existing_sqlite_shop_table(tmp_path: Path):
    db_file = tmp_path / "legacy.db"
    engine, _ = make_session_factory(f"sqlite+aiosqlite:///{db_file.as_posix()}")
    try:
        async with engine.begin() as conn:
            await conn.execute(text(
                "CREATE TABLE shops ("
                "id INTEGER PRIMARY KEY, name VARCHAR(120), category VARCHAR(20), "
                "address VARCHAR(255), district VARCHAR(120), latitude FLOAT, "
                "longitude FLOAT, open_hour INTEGER, close_hour INTEGER, is_active BOOLEAN)"
            ))

        await init_models(engine)

        async with engine.connect() as conn:
            columns = {
                row[1]
                for row in (await conn.execute(text("PRAGMA table_info(shops)"))).all()
            }
        assert "maps_url" in columns
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_booking_reminders_are_sent_once_to_accepted_users(tmp_path: Path):
    db_file = tmp_path / "reminders.db"
    settings = make_test_settings(f"sqlite+aiosqlite:///{db_file.as_posix()}")
    engine, session_factory = make_session_factory(settings.database_url)
    await init_models(engine)
    bot = make_fake_bot()
    now = datetime(2026, 12, 9, 23, 50, tzinfo=ZoneInfo(settings.timezone))
    reminder_datetime = now + timedelta(minutes=10)

    try:
        async with session_factory() as session:
            user = User(tg_id=321, full_name="Test User", lang="uz")
            shop = Shop(
                name="Night Barber",
                category="barber",
                address="Street 1",
                district="Olmazor",
                open_hour=0,
                close_hour=24,
            )
            session.add_all([user, shop])
            await session.commit()
            await session.refresh(shop)

            session.add_all([
                Booking(
                    user_id=user.tg_id,
                    customer_name=user.full_name,
                    shop_id=shop.id,
                    booking_date=reminder_datetime.date(),
                    booking_time=reminder_datetime.time(),
                    service_type="hair",
                    duration_minutes=45,
                    status="accepted",
                ),
                Booking(
                    user_id=user.tg_id,
                    customer_name=user.full_name,
                    shop_id=shop.id,
                    booking_date=reminder_datetime.date(),
                    booking_time=reminder_datetime.time(),
                    service_type="hair",
                    duration_minutes=45,
                    status="pending",
                ),
            ])
            await session.commit()

        sent = await send_due_booking_reminders(bot, session_factory, settings, now=now)
        assert sent == 1
        bot.send_message_mock.assert_awaited_once()
        assert "10 daqiqa" in bot.send_message_mock.await_args.args[1]

        async with session_factory() as session:
            bookings = list((await session.scalars(select(Booking).order_by(Booking.id))).all())
            assert bookings[0].reminder_sent is True
            assert bookings[1].reminder_sent is False

        assert await send_due_booking_reminders(bot, session_factory, settings, now=now) == 0
        bot.send_message_mock.assert_awaited_once()
    finally:
        await engine.dispose()


def test_booking_week_window_is_limited_to_seven_days():
    settings = make_test_settings("sqlite+aiosqlite:///:memory:")
    start, end = booking_week_window(settings)
    assert start <= end
    assert (end - start).days <= 6


@pytest.mark.asyncio
async def test_services_district_slots_and_concurrency(tmp_path: Path):
    db_file = tmp_path / "test.db"
    settings = make_test_settings(f"sqlite+aiosqlite:///{db_file.as_posix()}")
    engine, session_factory = make_session_factory(settings.database_url)
    await init_models(engine)

    try:
        assert normalize_district("Олмазор тумани") == "olmazor"
        assert normalize_district("Olmazor tumani") == "olmazor"
        assert normalize_district("Чилонзорский район") == "çilonzor"
        assert normalize_district("Chilonzor tumani") == "çilonzor"

        async with session_factory() as session:
            shop = Shop(
                name="Royal Cut",
                category="barber",
                address="https://maps.app.goo.gl/xyz",
                district="Olmazor",
                open_hour=9,
                close_hour=12,
                is_active=True,
            )
            inactive_shop = Shop(
                name="Closed Cut",
                category="barber",
                address="Olmazor 5",
                district="Olmazor",
                open_hour=9,
                close_hour=21,
                is_active=False,
            )
            session.add_all([shop, inactive_shop])
            await session.commit()
            await session.refresh(shop)

            found = await find_shops_by_address(
                session, "barber", "Олмазорский район", settings
            )
            assert [s.id for s in found] == [shop.id]

            slots_24 = working_slots(
                Shop(name="24h", address="a", open_hour=22, close_hour=24),
                date(2026, 12, 10),
                30,
            )
            assert slots_24 == [time(22, 0), time(22, 30), time(23, 0), time(23, 30)]
            assert working_slots(shop, date(2026, 12, 10), 0) == []

        target_day = datetime.now(ZoneInfo(settings.timezone)).date() + timedelta(
            days=2
        )

        async def attempt_book(uid: int):
            async with session_factory() as s:
                sh = await s.get(Shop, shop.id)
                return await create_booking(
                    s,
                    uid,
                    f"User {uid}",
                    sh,
                    target_day,
                    time(10, 0),
                    settings,
                    "hair",
                    45,
                )

        b1, b2 = await asyncio.gather(attempt_book(101), attempt_book(102))
        results = [b1, b2]
        assert sum(1 for r in results if r is not None) == 1
        assert sum(1 for r in results if r is None) == 1

        # Verify 45-min booking at 10:00 blocks 10:00 and 10:30, and leaves 09:30 unavailable for 45-min overlap!
        async with session_factory() as s:
            sh = await s.get(Shop, shop.id)
            free_45 = (
                await free_slots_range(s, sh, target_day, target_day, settings, 45)
            )[target_day]
            assert time(10, 0) not in free_45
            assert time(10, 30) not in free_45
            assert time(9, 30) not in free_45  # 09:30-10:15 overlaps 10:00
            assert time(9, 0) in free_45
            assert time(11, 0) in free_45

            # Mismatched duration rejected
            bad = await create_booking(
                s, 103, "X", sh, target_day, time(9, 0), settings, "hair", 30
            )
            assert bad is None
    finally:
        await engine.dispose()


# ---------- 4. End-to-end Dispatcher flow tests ----------


@pytest.mark.asyncio
async def test_full_bot_flows(tmp_path: Path):
    db_file = tmp_path / "e2e.db"
    settings = make_test_settings(
        f"sqlite+aiosqlite:///{db_file.as_posix()}", super_admin_ids=frozenset({9001})
    )
    engine, session_factory = make_session_factory(settings.database_url)
    await init_models(engine)
    dp = make_dispatcher(session_factory, settings)
    bot = make_fake_bot()

    uid = 1

    def next_id() -> int:
        nonlocal uid
        uid += 1
        return uid

    try:
        # 1. Superadmin adds a shop via FSM
        await dp.feed_update(
            bot, make_message_update(next_id(), 9001, "Boss", "/start")
        )
        await dp.feed_update(
            bot, make_callback_update(next_id(), 9001, "Boss", LangCB(code="uz").pack())
        )
        await dp.feed_update(
            bot,
            make_message_update(
                next_id(), 9001, "Boss", t("uz", "btn_superadmin_panel")
            ),
        )
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(), 9001, "Boss", SACB(action="add_shop").pack()
            ),
        )
        # Blank spaces must be rejected
        await dp.feed_update(bot, make_message_update(next_id(), 9001, "Boss", "   "))
        await dp.feed_update(
            bot, make_message_update(next_id(), 9001, "Boss", "Top Barber")
        )
        await dp.feed_update(
            bot,
            make_message_update(next_id(), 9001, "Boss", "12 Navoi Street"),
        )
        await dp.feed_update(
            bot, make_message_update(next_id(), 9001, "Boss", "Chilonzor")
        )
        await dp.feed_update(
            bot,
            make_callback_update(next_id(), 9001, "Boss", ShopHourCB(hour=9).pack()),
        )
        await dp.feed_update(
            bot,
            make_callback_update(next_id(), 9001, "Boss", ShopHourCB(hour=21).pack()),
        )
        await dp.feed_update(
            bot,
            make_message_update(next_id(), 9001, "Boss", t("uz", "btn_send_maps_link")),
        )
        await dp.feed_update(
            bot,
            make_message_update(next_id(), 9001, "Boss", "https://maps.app.goo.gl/top"),
        )

        async with session_factory() as s:
            shops = list((await s.scalars(select(Shop))).all())
            assert len(shops) == 1
            shop = shops[0]
            assert (
                shop.name == "Top Barber"
                and shop.open_hour == 9
                and shop.close_hour == 21
                and shop.address == "12 Navoi Street"
                and shop.maps_url == "https://maps.app.goo.gl/top"
            )

        # A second shop can be added by sharing a Telegram location instead.
        await dp.feed_update(
            bot,
            make_callback_update(next_id(), 9001, "Boss", SACB(action="add_shop").pack()),
        )
        await dp.feed_update(bot, make_message_update(next_id(), 9001, "Boss", "Geo Barber"))
        await dp.feed_update(bot, make_message_update(next_id(), 9001, "Boss", "Yunusobod Street 3"))
        await dp.feed_update(bot, make_message_update(next_id(), 9001, "Boss", "Yunusobod"))
        await dp.feed_update(
            bot,
            make_callback_update(next_id(), 9001, "Boss", ShopHourCB(hour=10).pack()),
        )
        await dp.feed_update(
            bot,
            make_callback_update(next_id(), 9001, "Boss", ShopHourCB(hour=20).pack()),
        )
        await dp.feed_update(
            bot,
            make_message_update(
                next_id(),
                9001,
                "Boss",
                location=Location(latitude=41.3, longitude=69.2),
            ),
        )
        async with session_factory() as s:
            geo_shop = await s.scalar(select(Shop).where(Shop.name == "Geo Barber"))
            assert geo_shop is not None
            assert geo_shop.latitude == 41.3 and geo_shop.longitude == 69.2
            assert geo_shop.maps_url is None

        # 2. Superadmin assigns partner 5001 (who already started bot)
        await dp.feed_update(
            bot, make_message_update(next_id(), 5001, "Partner Ali", "/start")
        )
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(), 5001, "Partner Ali", LangCB(code="uz").pack()
            ),
        )

        await dp.feed_update(
            bot,
            make_callback_update(next_id(), 9001, "Boss", SACB(action="assign").pack()),
        )
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(), 9001, "Boss", SAShopCB(shop_id=shop.id).pack()
            ),
        )
        await dp.feed_update(
            bot, make_message_update(next_id(), 9001, "Boss", "0")
        )  # rejected
        await dp.feed_update(bot, make_message_update(next_id(), 9001, "Boss", "5001"))

        async with session_factory() as s:
            partner = await s.get(User, 5001)
            assert (
                partner is not None
                and partner.role == "admin"
                and partner.shop_id == shop.id
            )

        # 3. Customer 2001 books 45-min haircut
        await dp.feed_update(
            bot, make_message_update(next_id(), 2001, "Client Vali", "/start")
        )
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(), 2001, "Client Vali", LangCB(code="uz").pack()
            ),
        )
        await dp.feed_update(
            bot,
            make_message_update(
                next_id(), 2001, "Client Vali", t("uz", "btn_barber_booking")
            ),
        )
        await dp.feed_update(
            bot, make_message_update(next_id(), 2001, "Client Vali", "Chilonzor")
        )
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(), 2001, "Client Vali", ShopCB(shop_id=shop.id).pack()
            ),
        )
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(),
                2001,
                "Client Vali",
                BookingServiceCB(shop_id=shop.id, kind="hair", duration=45).pack(),
            ),
        )

        target_day = datetime.now(ZoneInfo(settings.timezone)).date() + timedelta(
            days=2
        )
        ym = f"{target_day:%Y-%m}"
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(),
                2001,
                "Client Vali",
                DayCB(shop_id=shop.id, day=target_day.isoformat()).pack(),
            ),
        )
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(),
                2001,
                "Client Vali",
                TimeCB(shop_id=shop.id, day=target_day.isoformat(), hhmm="1000").pack(),
            ),
        )
        admin_booking_calls = [
            call
            for call in bot.send_message_mock.await_args_list
            if call.args and call.args[0] == 5001 and "Yangi bron" in str(call.args[1])
        ]
        assert admin_booking_calls
        assert admin_booking_calls[0].kwargs.get("reply_markup") is not None

        async with session_factory() as s:
            bookings = list((await s.scalars(select(Booking))).all())
            assert len(bookings) == 1
            booking = bookings[0]
            assert booking.service_type == "hair"
            assert booking.duration_minutes == 45
            assert booking.status == "pending"

        # 4. Expired callback after /start must NOT create a corrupted 30-min booking!
        await dp.feed_update(
            bot, make_message_update(next_id(), 2001, "Client Vali", "/start")
        )
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(),
                2001,
                "Client Vali",
                TimeCB(shop_id=shop.id, day=target_day.isoformat(), hhmm="1100").pack(),
            ),
        )
        async with session_factory() as s:
            assert len((await s.scalars(select(Booking))).all()) == 1

        # 5. The authorized shop admin decides bookings and gets the decision result
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(),
                2001,
                "Client Vali",
                DecideCB(booking_id=booking.id, action="ok").pack(),
            ),
        )
        async with session_factory() as s:
            assert (await s.get(Booking, booking.id)).status == "pending"

        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(),
                5001,
                "Partner Ali",
                DecideCB(booking_id=booking.id, action="ok").pack(),
            ),
        )
        accepted_edit_calls = [
            call
            for call in bot.edit_message_text_mock.await_args_list
            if "Qabul qilindi" in str(call.kwargs.get("text", ""))
        ]
        assert accepted_edit_calls
        assert accepted_edit_calls[-1].kwargs.get("reply_markup") is None
        async with session_factory() as s:
            assert (await s.get(Booking, booking.id)).status == "accepted"
        assert any(
            call.args[0] == 5001 and "Bron qabul qilindi" in call.args[1]
            for call in bot.send_message_mock.await_args_list
        )
        customer_accept_calls = [
            call
            for call in bot.send_message_mock.await_args_list
            if call.args
            and call.args[0] == 2001
            and "B r o n i n g i z" not in str(call.args[1])
            and "tasdiqlandi" in str(call.args[1])
        ]
        assert customer_accept_calls
        maps_markup = customer_accept_calls[-1].kwargs.get("reply_markup")
        assert maps_markup is not None
        assert maps_markup.inline_keyboard[0][0].url.startswith("https://")

        async with session_factory() as s:
            shop_record = await s.get(Shop, shop.id)
            rejected_booking = await create_booking(
                s,
                2002,
                "Client Vali",
                shop_record,
                target_day,
                time(12, 0),
                settings,
                "hair",
                45,
            )
        assert rejected_booking is not None
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(),
                5001,
                "Partner Ali",
                DecideCB(booking_id=rejected_booking.id, action="no").pack(),
            ),
        )
        async with session_factory() as s:
            assert (await s.get(Booking, rejected_booking.id)).status == "rejected"
        assert any(
            call.args[0] == 5001 and "Bron qabul qilinmadi" in call.args[1]
            for call in bot.send_message_mock.await_args_list
        )

        # 6. Menu views for user, admin, superadmin work cleanly
        await dp.feed_update(
            bot,
            make_message_update(
                next_id(), 2001, "Client Vali", t("uz", "btn_all_bookings")
            ),
        )
        await dp.feed_update(
            bot,
            make_message_update(
                next_id(), 2001, "Client Vali", t("uz", "btn_instructions")
            ),
        )
        await dp.feed_update(
            bot,
            make_message_update(
                next_id(), 5001, "Partner Ali", t("uz", "btn_partner_bookings")
            ),
        )
        admin_history_calls = [
            call
            for call in reversed(bot.send_message_mock.await_args_list)
            if call.args and call.args[0] == 5001
        ]
        assert admin_history_calls
        admin_history_markup = admin_history_calls[0].kwargs.get("reply_markup")
        assert admin_history_markup is not None
        period_texts = [
            button.text
            for row in admin_history_markup.inline_keyboard
            for button in row
        ]
        assert period_texts == [
            t("uz", "btn_history_today"),
            t("uz", "btn_history_week"),
            t("uz", "btn_history_month"),
        ]
        await dp.feed_update(
            bot,
            make_message_update(
                next_id(), 5001, "Partner Ali", t("uz", "btn_admin_panel")
            ),
        )
        await dp.feed_update(
            bot,
            make_message_update(
                next_id(), 9001, "Boss", t("uz", "btn_partner_bookings")
            ),
        )

        # 7. Superadmin inspects and deletes partner, then deactivates shop
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(), 9001, "Boss", SACB(action="remove_partner").pack()
            ),
        )
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(), 9001, "Boss", SAShopCB(shop_id=shop.id).pack()
            ),
        )
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(),
                9001,
                "Boss",
                PartnerActionCB(action="inspect", partner_id=5001).pack(),
            ),
        )
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(),
                9001,
                "Boss",
                PartnerActionCB(action="delete", partner_id=5001).pack(),
            ),
        )
        async with session_factory() as s:
            p = await s.get(User, 5001)
            assert p.role == "user" and p.shop_id is None

        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(), 9001, "Boss", SACB(action="remove_shop").pack()
            ),
        )
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(), 9001, "Boss", SAShopCB(shop_id=shop.id).pack()
            ),
        )
        await dp.feed_update(
            bot,
            make_callback_update(
                next_id(),
                9001,
                "Boss",
                SADeleteShopCB(shop_id=shop.id, action="confirm").pack(),
            ),
        )
        async with session_factory() as s:
            sh = await s.get(Shop, shop.id)
            assert sh.is_active is False
            assert (
                len((await s.scalars(select(Booking))).all()) == 2
            )  # booking history preserved
    finally:
        await engine.dispose()
