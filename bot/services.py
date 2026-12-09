import asyncio
import calendar
import logging
import re
from datetime import date, datetime, time, timedelta
from typing import Any
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import aiohttp
from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.config import Settings
from bot.i18n import t
from bot.keyboards import decide_kb, shop_maps_url
from bot.models import Booking, Shop, ShopClosedDate, User

log = logging.getLogger(__name__)

ACTIVE_STATUSES = ("pending", "accepted")
MIN_LEAD = timedelta(minutes=30)  # slots starting sooner than this are not offered
SERVICE_DURATIONS: dict[str, int] = {
    "hair": 45,
    "beard": 30,
    "hair_beard": 75,
}
_SHOP_BOOKING_LOCKS: dict[int, asyncio.Lock] = {}

CIRILLIC_TO_LATIN = str.maketrans({
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    "ў": "o'", "қ": "q", "ғ": "g'", "ҳ": "h",
})
DISTRICT_WORDS = {"district", "rayon", "tuman", "tumani", "region", "shahar", "shahri", "city"}


def _shop_lock(shop_id: int) -> asyncio.Lock:
    lock = _SHOP_BOOKING_LOCKS.get(shop_id)
    if lock is None:
        lock = asyncio.Lock()
        _SHOP_BOOKING_LOCKS[shop_id] = lock
    return lock


def is_http_url(value: str | None) -> bool:
    parsed = urlparse((value or "").strip())
    return parsed.scheme.lower() in {"http", "https"} and bool(parsed.netloc)


def is_google_maps_url(value: str | None) -> bool:
    try:
        parsed = urlparse((value or "").strip())
        host = (parsed.hostname or "").lower().rstrip(".")
    except ValueError:
        return False
    is_google_host = host == "google.com" or host.endswith(".google.com")
    return (
        parsed.scheme.lower() in {"http", "https"}
        and (is_google_host or host in {"maps.app.goo.gl", "goo.gl"})
    )


def service_label(lang: str | None, service_type: str | None) -> str:
    kind = service_type if service_type in SERVICE_DURATIONS else "hair"
    return t(lang, f"service_{kind}")


def normalize(text: str | None) -> str:
    value = (text or "").lower()
    for apostrophe in ("ʻ", "ʼ", "’", "‘", "`"):
        value = value.replace(apostrophe, "'")
    return re.sub(r"\s+", " ", value).strip()


def normalize_district(text: str | None) -> str:
    value = normalize(text).translate(CIRILLIC_TO_LATIN)
    value = value.replace("o'", "ö").replace("g'", "ğ")
    value = value.replace("sh", "ş").replace("ch", "ç")
    tokens = re.findall(r"[a-z0-9öğşç']+", value)
    normalized_tokens: list[str] = []
    for token in tokens:
        if token in DISTRICT_WORDS:
            continue
        for suffix in ("skiy", "skaya", "skoye", "ski"):
            if token.endswith(suffix) and len(token) > len(suffix) + 2:
                token = token[:-len(suffix)]
                if suffix == "skiy" and token.endswith("iy"):
                    token = token[:-1]
                break
        normalized_tokens.append(token)
    return " ".join(normalized_tokens)


def time_greeting(lang: str | None, settings: Settings, current_dt: datetime | None = None) -> str:
    now_dt = current_dt or datetime.now(ZoneInfo(settings.timezone))
    hm = (now_dt.hour, now_dt.minute)
    if (6, 0) <= hm <= (8, 0):
        key = "greeting_morning"
    elif (8, 1) <= hm <= (17, 0):
        key = "greeting_day"
    else:
        key = "greeting_evening"
    return t(lang, key)


def welcome_text(lang: str | None, full_name: str, settings: Settings, current_dt: datetime | None = None) -> str:
    greeting = time_greeting(lang, settings, current_dt)
    clean_name = full_name.strip()
    if clean_name:
        return t(lang, "welcome", greeting=greeting, name=clean_name)
    return t(lang, "welcome_nameless", greeting=greeting)


def booking_window(settings: Settings) -> tuple[date, date]:
    today = datetime.now(ZoneInfo(settings.timezone)).date()
    return today, today + timedelta(days=settings.booking_days_ahead - 1)


def booking_week_window(settings: Settings) -> tuple[date, date]:
    start, configured_end = booking_window(settings)
    return start, min(configured_end, start + timedelta(days=6))


def booking_history_bounds(today: date, period: str) -> tuple[date, date] | None:
    if period == "today":
        return today, today
    if period == "week":
        start = today - timedelta(days=today.weekday())
        return start, start + timedelta(days=6)
    if period == "month":
        end_day = calendar.monthrange(today.year, today.month)[1]
        return today.replace(day=1), today.replace(day=end_day)
    return None


async def shops_by_category(session: AsyncSession, category: str) -> list[Shop]:
    result = await session.scalars(
        select(Shop).where(Shop.category == category, Shop.is_active.is_(True)).order_by(Shop.id)
    )
    return list(result.all())


async def resolve_district_with_groq(query: str, districts: list[str], settings: Settings) -> str:
    if not settings.groq_api_key or not districts:
        return ""

    prompt = (
        "You normalize an Uzbek/Russian/English district name. "
        "Return ONLY one exact value from the provided list, or an empty string. "
        "Do not explain.\n"
        f"Known districts: {districts}\n"
        f"User text: {query}"
    )
    payload: dict[str, Any] = {
        "model": settings.groq_model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": 20,
    }
    try:
        async with aiohttp.ClientSession() as http:
            async with http.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.groq_api_key}"},
                json=payload,
                timeout=aiohttp.ClientTimeout(total=12),
            ) as response:
                if response.status != 200:
                    return ""
                data = await response.json()
    except (aiohttp.ClientError, TimeoutError, ValueError):
        return ""

    choices = data.get("choices") or []
    if not choices or not isinstance(choices[0], dict):
        return ""
    content = choices[0].get("message", {}).get("content", "")
    answer = normalize(content)
    known = {normalize(district): district for district in districts}
    return known.get(answer, "")


async def find_shops_by_address(session: AsyncSession, category: str, query: str, settings: Settings | None = None) -> list[Shop]:
    q = normalize_district(query)
    if len(q) < 3:
        return []
    shops = await shops_by_category(session, category)
    found = _match_shops_by_normalized_address(shops, q)
    if found or settings is None:
        return found

    districts = sorted({shop.district.strip() for shop in shops if shop.district.strip()})
    resolved = await resolve_district_with_groq(query, districts, settings)
    return _match_shops_by_normalized_address(shops, normalize_district(resolved)) if resolved else []


def _match_shops_by_normalized_address(shops: list[Shop], query: str) -> list[Shop]:
    if not query:
        return []
    found: list[Shop] = []
    for shop in shops:
        district = normalize_district(shop.district)
        address = normalize_district(shop.address)
        if (district and (district in query or query in district)) or query in address:
            found.append(shop)
    return found


def _shop_close_datetime(shop: Shop, day: date) -> datetime:
    if shop.close_hour == 24:
        return datetime.combine(day + timedelta(days=1), time.min)
    return datetime.combine(day, time(shop.close_hour, 0))


def working_slots(shop: Shop, day: date, slot_minutes: int) -> list[time]:
    if slot_minutes <= 0 or not (0 <= shop.open_hour <= 23 and shop.open_hour < shop.close_hour <= 24):
        return []
    slots: list[time] = []
    current = datetime.combine(day, time(shop.open_hour, 0))
    end = _shop_close_datetime(shop, day)
    step = timedelta(minutes=slot_minutes)
    while current + step <= end:
        slots.append(current.time())
        current += step
    return slots


async def free_slots_range(
    session: AsyncSession,
    shop: Shop,
    start: date,
    end: date,
    settings: Settings,
    duration_minutes: int = 30,
) -> dict[date, list[time]]:
    if not shop.is_active or duration_minutes <= 0:
        return {}
    if not (0 <= shop.open_hour <= 23 and shop.open_hour < shop.close_hour <= 24):
        return {}

    now = datetime.now(ZoneInfo(settings.timezone)).replace(tzinfo=None)
    earliest = now + MIN_LEAD

    rows = await session.execute(
        select(Booking.booking_date, Booking.booking_time, Booking.duration_minutes).where(
            Booking.shop_id == shop.id,
            Booking.booking_date >= start,
            Booking.booking_date <= end,
            Booking.status.in_(ACTIVE_STATUSES),
        )
    )
    taken = [(d, tm, minutes or 30) for d, tm, minutes in rows.all()]
    closed_rows = await session.scalars(
        select(ShopClosedDate.closed_date).where(
            ShopClosedDate.shop_id == shop.id,
            ShopClosedDate.closed_date >= start,
            ShopClosedDate.closed_date <= end,
        )
    )
    closed_dates = set(closed_rows.all())

    result: dict[date, list[time]] = {}
    day = start
    while day <= end:
        result[day] = []
        if (shop.weekly_off_day is not None and day.weekday() == shop.weekly_off_day) or day in closed_dates:
            day += timedelta(days=1)
            continue
        close_time = _shop_close_datetime(shop, day)
        for slot in working_slots(shop, day, settings.slot_minutes):
            slot_start = datetime.combine(day, slot)
            slot_end = slot_start + timedelta(minutes=duration_minutes)
            if slot_start < earliest or slot_end > close_time:
                continue

            overlaps = any(
                taken_day == day
                and slot_start < datetime.combine(taken_day, taken_time) + timedelta(minutes=taken_duration)
                and slot_end > datetime.combine(taken_day, taken_time)
                for taken_day, taken_time, taken_duration in taken
            )
            if not overlaps:
                result[day].append(slot)
        day += timedelta(days=1)
    return result


async def create_booking(
    session: AsyncSession,
    user_id: int,
    customer_name: str,
    shop: Shop,
    day: date,
    slot: time,
    settings: Settings,
    service_type: str = "hair",
    duration_minutes: int | None = None,
) -> Booking | None:
    if not shop.is_active or service_type not in SERVICE_DURATIONS:
        return None
    canonical_duration = SERVICE_DURATIONS[service_type] if duration_minutes is None else duration_minutes
    if canonical_duration != SERVICE_DURATIONS[service_type]:
        return None

    async with _shop_lock(shop.id):
        free = (await free_slots_range(session, shop, day, day, settings, canonical_duration)).get(day, [])
        if slot not in free:
            return None  # someone took it, or it is in the past
        booking = Booking(
            user_id=user_id,
            customer_name=customer_name,
            shop_id=shop.id,
            booking_date=day,
            booking_time=slot,
            service_type=service_type,
            duration_minutes=canonical_duration,
            status="pending",
        )
        session.add(booking)
        await session.commit()
        await session.refresh(booking)
        return booking


async def notify_shop_admins(
    bot: Bot, session: AsyncSession, settings: Settings, booking: Booking, shop: Shop
) -> None:
    admins = list(
        (await session.scalars(select(User).where(User.role == "admin", User.shop_id == shop.id))).all()
    )
    shop_admin_recipients = [(a.tg_id, a.lang) for a in admins]
    superadmin_recipients = [(sid, None) for sid in settings.super_admin_ids]

    for tg_id, lang in shop_admin_recipients:
        text = t(
            lang,
            "admin_new_booking",
            id=booking.id,
            customer=booking.customer_name,
            shop=shop.name,
            date=f"{booking.booking_date:%d.%m.%Y}",
            time=f"{booking.booking_time:%H:%M}",
        )
        text += f"\n{service_label(lang, booking.service_type)}"
        try:
            await bot.send_message(tg_id, text, reply_markup=decide_kb(lang, booking.id))
        except TelegramAPIError as exc:
            log.warning("Admin %s ga xabar yuborilmadi: %s", tg_id, exc)

    if not shop_admin_recipients:
        for tg_id, lang in superadmin_recipients:
            text = t(
                lang,
                "admin_new_booking",
                id=booking.id,
                customer=booking.customer_name,
                shop=shop.name,
                date=f"{booking.booking_date:%d.%m.%Y}",
                time=f"{booking.booking_time:%H:%M}",
            )
            text += f"\n{service_label(lang, booking.service_type)}"
            try:
                await bot.send_message(tg_id, text, reply_markup=decide_kb(lang, booking.id))
            except TelegramAPIError as exc:
                log.warning("Bosh admin %s ga xabar yuborilmadi: %s", tg_id, exc)


async def notify_customer(bot: Bot, session: AsyncSession, booking: Booking, shop: Shop, accepted: bool) -> None:
    user = await session.get(User, booking.user_id)
    lang = user.lang if user else None
    key = "booking_accepted_user" if accepted else "booking_rejected_user"
    text = t(
        lang,
        key,
        shop=shop.name,
        date=f"{booking.booking_date:%d.%m.%Y}",
        time=f"{booking.booking_time:%H:%M}",
    )
    text += f"\n{service_label(lang, booking.service_type)}"
    reply_markup = None
    if accepted:
        reply_markup = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(
                text=t(lang, "btn_open_maps"),
                url=shop_maps_url(shop),
            )
        ]])
    try:
        await bot.send_message(booking.user_id, text, reply_markup=reply_markup)
    except TelegramAPIError as exc:
        log.warning("Foydalanuvchi %s ga xabar yuborilmadi: %s", booking.user_id, exc)


async def send_due_booking_reminders(
    bot: Bot,
    session_factory: async_sessionmaker,
    settings: Settings,
    now: datetime | None = None,
) -> int:
    timezone = ZoneInfo(settings.timezone)
    current = now or datetime.now(timezone)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone)
    else:
        current = current.astimezone(timezone)

    window_start = current + timedelta(minutes=9)
    window_end = current + timedelta(minutes=10)
    sent_count = 0
    async with session_factory() as session:
        bookings = list((await session.scalars(
            select(Booking).where(
                Booking.status == "accepted",
                Booking.reminder_sent.is_(False),
                Booking.booking_date >= window_start.date(),
                Booking.booking_date <= window_end.date(),
            )
        )).all())

        for booking in bookings:
            starts_at = datetime.combine(booking.booking_date, booking.booking_time).replace(tzinfo=timezone)
            if not window_start <= starts_at <= window_end:
                continue

            user = await session.get(User, booking.user_id)
            shop = await session.get(Shop, booking.shop_id)
            if user is None or shop is None:
                continue

            text = t(
                user.lang,
                "booking_reminder",
                shop=shop.name,
                date=f"{booking.booking_date:%d.%m.%Y}",
                time=f"{booking.booking_time:%H:%M}",
            )
            try:
                await bot.send_message(booking.user_id, text)
            except TelegramAPIError as exc:
                log.warning("Bron eslatmasi %s foydalanuvchiga yuborilmadi: %s", booking.user_id, exc)
                continue

            booking.reminder_sent = True
            await session.commit()
            sent_count += 1

    return sent_count


async def notify_shop_admins_booking_decision(
    bot: Bot,
    session: AsyncSession,
    booking: Booking,
    shop: Shop,
    accepted: bool,
) -> None:
    admins = list(
        (await session.scalars(
            select(User).where(User.role == "admin", User.shop_id == shop.id)
        )).all()
    )
    key = "admin_booking_accepted" if accepted else "admin_booking_rejected"
    for admin in admins:
        text = t(
            admin.lang,
            key,
            id=booking.id,
            customer=booking.customer_name or "—",
            shop=shop.name,
            date=f"{booking.booking_date:%d.%m.%Y}",
            time=f"{booking.booking_time:%H:%M}",
        )
        text += f"\n{service_label(admin.lang, booking.service_type)}"
        try:
            await bot.send_message(admin.tg_id, text)
        except TelegramAPIError as exc:
            log.warning("Admin %s ga bron natijasi yuborilmadi: %s", admin.tg_id, exc)
