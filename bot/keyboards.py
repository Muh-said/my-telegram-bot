from datetime import date, time
from urllib.parse import quote_plus, urlparse

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from bot.callbacks import (
    BookingServiceCB,
    ClosedDateCB,
    DayCB,
    DecideCB,
    HistoryCB,
    HistoryShopCB,
    LangCB,
    MonthCB,
    PartnerActionCB,
    SACB,
    SADeleteShopCB,
    SAShopCB,
    ShopCB,
    ShopHourCB,
    ScheduleHourCB,
    TimeCB,
    WeekDayCB,
)
from bot.i18n import LANG_NAMES, LANGS, t
from bot.models import Shop, User

SERVICE_CATALOG: tuple[tuple[str, int, str], ...] = (
    ("hair", 45, "service_hair"),
    ("beard", 30, "service_beard"),
    ("hair_beard", 75, "service_hair_beard"),
)


def _grid(buttons: list[InlineKeyboardButton], per_row: int) -> list[list[InlineKeyboardButton]]:
    return [buttons[i : i + per_row] for i in range(0, len(buttons), per_row)]


def _is_http_url(value: str | None) -> bool:
    parsed = urlparse((value or "").strip())
    return parsed.scheme.lower() in {"http", "https"} and bool(parsed.netloc)


def lang_kb() -> InlineKeyboardMarkup:
    row = [InlineKeyboardButton(text=LANG_NAMES[c], callback_data=LangCB(code=c).pack()) for c in LANGS]
    return InlineKeyboardMarkup(inline_keyboard=[row])


def main_menu_kb(lang: str, role: str) -> ReplyKeyboardMarkup:
    booking_button_key = "btn_barber_booking_admin" if role == "admin" else "btn_barber_booking"
    rows = [
        [KeyboardButton(text=t(lang, booking_button_key))],
        [KeyboardButton(text=t(lang, "btn_all_bookings")), KeyboardButton(text=t(lang, "btn_instructions"))],
    ]

    if role == "admin":
        rows.append([KeyboardButton(text=t(lang, "btn_partner_bookings"))])
        rows.append([
            KeyboardButton(text=t(lang, "btn_work_schedule_edit")),
            KeyboardButton(text=t(lang, "btn_closed_day_admin")),
        ])
    elif role == "superadmin":
        rows.append([KeyboardButton(text=t(lang, "btn_partner_bookings"))])
        rows.append([
            KeyboardButton(text=t(lang, "btn_superadmin_panel")),
            KeyboardButton(text=t(lang, "btn_admin_panel")),
        ])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def location_or_skip_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t(lang, "btn_send_maps_link"))],
            [KeyboardButton(text=t(lang, "btn_share_location"), request_location=True)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def shop_maps_url(shop: Shop) -> str:
    if shop.latitude is not None and shop.longitude is not None:
        return f"https://www.google.com/maps/search/?api=1&query={shop.latitude},{shop.longitude}"

    maps_url = (shop.maps_url or "").strip()
    if _is_http_url(maps_url):
        return maps_url

    address = (shop.address or "").strip()
    if _is_http_url(address):
        return address
    query = quote_plus(", ".join(part for part in (shop.name, shop.district, address) if part))
    return f"https://www.google.com/maps/search/?api=1&query={query}"


def shops_list_kb(shops: list[Shop], lang: str) -> InlineKeyboardMarkup:
    rows = []
    for shop in shops:
        rows.append([InlineKeyboardButton(text=f"🏪 {shop.name}", callback_data=ShopCB(shop_id=shop.id).pack())])
        has_coordinates = shop.latitude is not None and shop.longitude is not None
        has_maps_url = _is_http_url(shop.maps_url) or _is_http_url(shop.address)
        if has_coordinates or has_maps_url:
            rows.append([InlineKeyboardButton(text=t(lang, "btn_open_maps"), url=shop_maps_url(shop))])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def booking_service_kb(lang: str, shop_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, label_key),
                    callback_data=BookingServiceCB(shop_id=shop_id, kind=kind, duration=duration).pack(),
                )
            ]
            for kind, duration, label_key in SERVICE_CATALOG
        ]
    )


def months_kb(shop_id: int, months: list[str]) -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(text=f"{ym[5:]}.{ym[:4]}", callback_data=MonthCB(shop_id=shop_id, ym=ym).pack())
        for ym in months
    ]
    return InlineKeyboardMarkup(inline_keyboard=_grid(buttons, 3))


def days_kb(shop_id: int, days: list[date], lang: str = "uz") -> InlineKeyboardMarkup:
    weekday_keys = (
        "weekday_mon", "weekday_tue", "weekday_wed", "weekday_thu",
        "weekday_fri", "weekday_sat", "weekday_sun",
    )
    buttons = [
        InlineKeyboardButton(
            text=f"{t(lang, weekday_keys[d.weekday()])} {d:%d.%m}",
            callback_data=DayCB(shop_id=shop_id, day=d.isoformat()).pack(),
        )
        for d in days
    ]
    return InlineKeyboardMarkup(inline_keyboard=_grid(buttons, 2))


def times_kb(shop_id: int, day: date, slots: list[time]) -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(
            text=f"{s:%H:%M}",
            callback_data=TimeCB(shop_id=shop_id, day=day.isoformat(), hhmm=f"{s:%H%M}").pack(),
        )
        for s in slots
    ]
    return InlineKeyboardMarkup(inline_keyboard=_grid(buttons, 4))


def decide_kb(lang: str | None, booking_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_accept"),
                    callback_data=DecideCB(booking_id=booking_id, action="ok").pack(),
                ),
                InlineKeyboardButton(
                    text=t(lang, "btn_reject"),
                    callback_data=DecideCB(booking_id=booking_id, action="no").pack(),
                ),
            ]
        ]
    )


def superadmin_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "btn_sa_add_shop"), callback_data=SACB(action="add_shop").pack())],
            [InlineKeyboardButton(text=t(lang, "btn_sa_remove_shop"), callback_data=SACB(action="remove_shop").pack())],
            [InlineKeyboardButton(text=t(lang, "btn_sa_assign"), callback_data=SACB(action="assign").pack())],
            [InlineKeyboardButton(text=t(lang, "btn_sa_remove_partner"), callback_data=SACB(action="remove_partner").pack())],
        ]
    )


def partner_remove_list_kb(partners: list[User], lang: str) -> InlineKeyboardMarkup:
    rows = []
    for partner in partners:
        rows.append([
            InlineKeyboardButton(
                text=f"👤 {partner.full_name or 'Partner'} · ID {partner.tg_id}",
                callback_data=PartnerActionCB(action="inspect", partner_id=partner.tg_id).pack(),
            ),
            InlineKeyboardButton(
                text=t(lang, "partner_action_delete"),
                callback_data=PartnerActionCB(action="delete", partner_id=partner.tg_id).pack(),
            ),
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def sa_shops_kb(shops: list[Shop]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"🏪 {s.name}", callback_data=SAShopCB(shop_id=s.id).pack())] for s in shops
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def shop_delete_confirm_kb(lang: str, shop_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(
            text=t(lang, "btn_confirm_shop_delete"),
            callback_data=SADeleteShopCB(shop_id=shop_id, action="confirm").pack(),
        ),
        InlineKeyboardButton(
            text=t(lang, "btn_cancel_shop_delete"),
            callback_data=SADeleteShopCB(shop_id=shop_id, action="cancel").pack(),
        ),
    ]])


def shop_hours_kb(start_hour: int, end_hour: int) -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(
            text=f"{hour:02d}:00",
            callback_data=ShopHourCB(hour=hour).pack(),
        )
        for hour in range(start_hour, end_hour)
    ]
    return InlineKeyboardMarkup(inline_keyboard=_grid(buttons, 4))


def schedule_hours_kb(start_hour: int, end_hour: int) -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(
            text=f"{hour:02d}:00",
            callback_data=ScheduleHourCB(hour=hour).pack(),
        )
        for hour in range(start_hour, end_hour)
    ]
    return InlineKeyboardMarkup(inline_keyboard=_grid(buttons, 4))


def weekdays_kb(lang: str) -> InlineKeyboardMarkup:
    labels = (
        "weekday_mon", "weekday_tue", "weekday_wed",
        "weekday_thu", "weekday_fri", "weekday_sat", "weekday_sun",
    )
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(
            text=t(lang, labels[day]),
            callback_data=WeekDayCB(day=day).pack(),
        )
        for day in range(7)
    ]])


def closed_days_kb(days: list[date]) -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(
            text=f"{d:%d.%m}",
            callback_data=ClosedDateCB(day=d.isoformat()).pack(),
        )
        for d in days
    ]
    return InlineKeyboardMarkup(inline_keyboard=_grid(buttons, 4))


def booking_history_kb(lang: str, shop_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(
            text=t(lang, "btn_history_today"),
            callback_data=HistoryCB(period="today", shop_id=shop_id).pack(),
        ),
        InlineKeyboardButton(
            text=t(lang, "btn_history_week"),
            callback_data=HistoryCB(period="week", shop_id=shop_id).pack(),
        ),
        InlineKeyboardButton(
            text=t(lang, "btn_history_month"),
            callback_data=HistoryCB(period="month", shop_id=shop_id).pack(),
        ),
    ]])


def booking_history_shops_kb(shops: list[Shop], lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=f"🏪 {shop.name}",
            callback_data=HistoryShopCB(shop_id=shop.id).pack(),
        )]
        for shop in shops
    ])
