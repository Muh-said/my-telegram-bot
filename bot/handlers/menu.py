from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.callbacks import ClosedDateCB, HistoryCB, HistoryShopCB, ScheduleHourCB, WeekDayCB
from bot.filters import ButtonText, HasRole
from bot.i18n import t
from bot.keyboards import (
    booking_history_kb,
    booking_history_shops_kb,
    closed_days_kb,
    lang_kb,
    superadmin_kb,
    schedule_hours_kb,
    weekdays_kb,
)
from bot.models import Booking, Shop, ShopClosedDate, User
from bot.services import booking_history_bounds, service_label
from bot.states import BookingStates, ScheduleStates

router = Router(name="menu")

MAX_TEXT_LEN = 3800
MAX_CARDS_PER_VIEW = 25

STATUS_KEYS = {
    "pending": "status_pending",
    "accepted": "status_accepted",
    "rejected": "status_rejected",
}


async def _send_chunked_lines(message: Message, title: str, lines: list[str]) -> None:
    current = title
    for line in lines:
        candidate = f"{current}\n{line}" if current else line
        if len(candidate) > MAX_TEXT_LEN:
            await message.answer(current)
            current = line
        else:
            current = candidate
    if current:
        await message.answer(current)


def _history_chunks(title: str, lines: list[str]) -> list[str]:
    chunks: list[str] = []
    current = title
    for line in lines:
        candidate = f"{current}\n{line}" if current else line
        if len(candidate) > MAX_TEXT_LEN:
            if current:
                chunks.append(current)
            current = line
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


async def _send_booking_cards(
    message: Message,
    rows: list[tuple[Booking, str]],
    lang: str,
    include_status: bool,
) -> None:
    for booking, shop_name in rows:
        text = t(
            lang,
            "admin_new_booking",
            id=booking.id,
            customer=booking.customer_name,
            shop=shop_name,
            date=f"{booking.booking_date:%d.%m.%Y}",
            time=f"{booking.booking_time:%H:%M}",
        )
        text += f"\n{service_label(lang, booking.service_type)}"
        if include_status:
            text += f"\n{t(lang, STATUS_KEYS.get(booking.status, 'status_pending'))}"
        await message.answer(text)


@router.message(Command("language"))
async def change_language(message: Message, state: FSMContext, lang: str) -> None:
    await state.clear()
    await message.answer(t(lang, "choose_lang"), reply_markup=lang_kb())


@router.message(ButtonText("btn_all_bookings"))
async def all_bookings(message: Message, state: FSMContext, session: AsyncSession, db_user: User, lang: str) -> None:
    await state.clear()
    rows = (
        await session.execute(
            select(Booking, Shop.name)
            .join(Shop, Shop.id == Booking.shop_id)
            .where(Booking.user_id == db_user.tg_id)
            .order_by(Booking.booking_date.desc(), Booking.booking_time.desc())
            .limit(30)
        )
    ).all()
    if not rows:
        await message.answer(t(lang, "no_bookings"))
        return

    lines = [
        f"• {booking.booking_date:%d.%m.%Y} {booking.booking_time:%H:%M} — {shop_name} "
        f"({service_label(lang, booking.service_type)}) — {t(lang, STATUS_KEYS.get(booking.status, 'status_pending'))}"
        for booking, shop_name in rows
    ]
    await _send_chunked_lines(message, t(lang, "my_bookings_title"), lines)


@router.message(ButtonText("btn_instructions"))
async def instructions(message: Message, state: FSMContext, lang: str, role: str) -> None:
    await state.clear()
    guide_key = {
        "admin": "instructions_admin",
        "superadmin": "instructions_superadmin",
    }.get(role, "instructions_user")
    await message.answer(t(lang, guide_key))


@router.message(ButtonText("btn_work_schedule_edit"), HasRole("admin"))
async def work_schedule_start(
    message: Message,
    state: FSMContext,
    db_user: User,
    lang: str,
) -> None:
    if db_user.shop_id is None:
        await message.answer(t(lang, "admin_no_shop"))
        return
    await state.clear()
    await state.set_state(ScheduleStates.start_hour)
    await message.answer(t(lang, "schedule_ask_start"), reply_markup=schedule_hours_kb(0, 24))


@router.callback_query(ScheduleStates.start_hour, ScheduleHourCB.filter(), HasRole("admin"))
async def schedule_start_hour(
    callback: CallbackQuery,
    callback_data: ScheduleHourCB,
    state: FSMContext,
    lang: str,
) -> None:
    if not 0 <= callback_data.hour <= 23:
        await callback.answer(t(lang, "sa_bad_hour"), show_alert=True)
        return
    await state.update_data(start_hour=callback_data.hour)
    await state.set_state(ScheduleStates.end_hour)
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            t(lang, "schedule_ask_end"),
            reply_markup=schedule_hours_kb(callback_data.hour + 1, 25),
        )


@router.callback_query(ScheduleStates.end_hour, ScheduleHourCB.filter(), HasRole("admin"))
async def schedule_end_hour(
    callback: CallbackQuery,
    callback_data: ScheduleHourCB,
    state: FSMContext,
    lang: str,
) -> None:
    data = await state.get_data()
    start_hour = data.get("start_hour")
    if start_hour is None or not int(start_hour) < callback_data.hour <= 24:
        await callback.answer(t(lang, "sa_close_after_open"), show_alert=True)
        return
    await state.update_data(end_hour=callback_data.hour)
    await state.set_state(ScheduleStates.off_day)
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(t(lang, "schedule_ask_off_day"), reply_markup=weekdays_kb(lang))


@router.callback_query(ScheduleStates.off_day, WeekDayCB.filter(), HasRole("admin"))
async def schedule_off_day(
    callback: CallbackQuery,
    callback_data: WeekDayCB,
    state: FSMContext,
    session: AsyncSession,
    db_user: User,
    lang: str,
) -> None:
    data = await state.get_data()
    if db_user.shop_id is None:
        await state.clear()
        await callback.answer(t(lang, "admin_no_shop"), show_alert=True)
        return
    shop = await session.get(Shop, db_user.shop_id)
    if shop is None:
        await state.clear()
        await callback.answer(t(lang, "shop_not_found"), show_alert=True)
        return
    shop.open_hour = int(data["start_hour"])
    shop.close_hour = int(data["end_hour"])
    shop.weekly_off_day = callback_data.day
    await session.commit()
    await state.clear()
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(t(
            lang,
            "schedule_saved",
            open=f"{shop.open_hour:02d}:00",
            close=f"{shop.close_hour:02d}:00",
        ))


@router.message(ButtonText("btn_closed_day_admin"), HasRole("admin"))
async def closed_day_start(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
    db_user: User,
    lang: str,
    settings,
) -> None:
    await state.clear()
    if db_user.shop_id is None:
        await message.answer(t(lang, "admin_no_shop"))
        return
    today = datetime.now(ZoneInfo(settings.timezone)).date()
    closed_rows = set((await session.scalars(
        select(ShopClosedDate.closed_date).where(
            ShopClosedDate.shop_id == db_user.shop_id,
            ShopClosedDate.closed_date >= today,
        )
    )).all())
    days = [today + timedelta(days=i) for i in range(0, 31) if today + timedelta(days=i) not in closed_rows]
    await message.answer(t(lang, "closed_day_choose"), reply_markup=closed_days_kb(days))


@router.callback_query(ClosedDateCB.filter(), HasRole("admin"))
async def closed_day_selected(
    callback: CallbackQuery,
    callback_data: ClosedDateCB,
    session: AsyncSession,
    db_user: User,
    lang: str,
) -> None:
    if db_user.shop_id is None:
        await callback.answer(t(lang, "admin_no_shop"), show_alert=True)
        return
    try:
        day = date.fromisoformat(callback_data.day)
    except ValueError:
        await callback.answer(t(lang, "invalid_action"), show_alert=True)
        return
    existing = (await session.execute(
        select(ShopClosedDate).where(
            ShopClosedDate.shop_id == db_user.shop_id,
            ShopClosedDate.closed_date == day,
        )
    )).scalar_one_or_none()
    if existing is None:
        session.add(ShopClosedDate(shop_id=db_user.shop_id, closed_date=day))
        await session.commit()
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(t(lang, "closed_day_saved", day=f"{day:%d.%m.%Y}"))


@router.message(ButtonText("btn_barber_booking"))
@router.message(ButtonText("btn_barber_booking_admin"))
async def open_barber(message: Message, state: FSMContext, lang: str, role: str) -> None:
    if role == "admin":
        await state.clear()
        await message.answer(t(lang, "not_allowed"), reply_markup=main_menu_kb(lang, role))
        return
    await state.clear()
    await state.set_state(BookingStates.await_address)
    await message.answer(t(lang, "ask_address"))


@router.message(ButtonText("btn_partner_bookings"), HasRole("admin", "superadmin"))
async def partner_bookings(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
    db_user: User,
    role: str,
    lang: str,
) -> None:
    await state.clear()
    if role == "admin":
        if db_user.shop_id is None:
            await message.answer(t(lang, "admin_no_shop"))
            return
        shop = await session.get(Shop, db_user.shop_id)
        if shop is None or not shop.is_active:
            await message.answer(t(lang, "shop_not_found"))
            return
        await message.answer(
            t(lang, "booking_history_choose_period", shop=shop.name),
            reply_markup=booking_history_kb(lang, shop.id),
        )
        return

    shops = list((await session.scalars(
        select(Shop)
        .where(Shop.is_active.is_(True), Shop.category == "barber")
        .order_by(Shop.name)
    )).all())
    if not shops:
        await message.answer(t(lang, "sa_no_shops"))
        return
    await message.answer(
        t(lang, "booking_history_choose_shop"),
        reply_markup=booking_history_shops_kb(shops, lang),
    )


@router.callback_query(HistoryShopCB.filter())
async def booking_history_shop_selected(
    callback: CallbackQuery,
    callback_data: HistoryShopCB,
    session: AsyncSession,
    db_user: User,
    role: str,
    lang: str,
) -> None:
    shop = await session.get(Shop, callback_data.shop_id)
    if (
        shop is None
        or not shop.is_active
        or (role == "admin" and db_user.shop_id != shop.id)
    ):
        await callback.answer(t(lang, "shop_not_found"), show_alert=True)
        return
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            t(lang, "booking_history_choose_period", shop=shop.name),
            reply_markup=booking_history_kb(lang, shop.id),
        )


@router.callback_query(HistoryCB.filter())
async def booking_history_period(
    callback: CallbackQuery,
    callback_data: HistoryCB,
    session: AsyncSession,
    db_user: User,
    role: str,
    lang: str,
    settings,
) -> None:
    today = datetime.now(ZoneInfo(settings.timezone)).date()
    bounds = booking_history_bounds(today, callback_data.period)
    if bounds is None:
        await callback.answer(t(lang, "invalid_action"), show_alert=True)
        return
    start, end = bounds
    if callback_data.period == "today":
        title_key = "history_title_today"
    elif callback_data.period == "week":
        title_key = "history_title_week"
    else:
        title_key = "history_title_month"

    query = (
        select(Booking, Shop.name)
        .join(Shop, Shop.id == Booking.shop_id)
        .where(
            Booking.shop_id == callback_data.shop_id,
            Booking.booking_date >= start,
            Booking.booking_date <= end,
        )
    )
    if role == "admin":
        if db_user.shop_id != callback_data.shop_id:
            await callback.answer(t(lang, "not_allowed"), show_alert=True)
            return
    elif role != "superadmin":
        await callback.answer(t(lang, "not_allowed"), show_alert=True)
        return

    rows = list((await session.execute(
        query.order_by(Booking.booking_date.desc(), Booking.booking_time.desc(), Booking.id.desc())
    )).all())
    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    if not rows:
        empty_key = "admin_all_bookings_empty" if role == "superadmin" else "history_empty"
        await callback.message.edit_text(
            t(lang, empty_key),
            reply_markup=booking_history_kb(lang, callback_data.shop_id),
        )
        return

    lines = [
        f"#{booking.id} • {booking.booking_date:%d.%m.%Y} {booking.booking_time:%H:%M} "
        f"— {booking.customer_name or '-'} — {shop_name} "
        f"({service_label(lang, booking.service_type)}) — {t(lang, STATUS_KEYS.get(booking.status, 'status_pending'))}"
        for booking, shop_name in rows
    ]
    chunks = _history_chunks(t(lang, title_key), lines)
    await callback.message.edit_text(
        chunks[0],
        reply_markup=booking_history_kb(lang, callback_data.shop_id),
    )
    for chunk in chunks[1:]:
        await callback.message.answer(chunk)


@router.message(ButtonText("btn_admin_panel"), HasRole("superadmin"))
async def admin_panel(message: Message, state: FSMContext, session: AsyncSession, db_user: User, role: str, lang: str) -> None:
    await state.clear()
    query = (
        select(Booking, Shop.name)
        .join(Shop, Shop.id == Booking.shop_id)
        .where(Booking.status == "pending")
    )
    if role == "admin":
        if db_user.shop_id is None:
            await message.answer(t(lang, "admin_no_pending"))
            return
        query = query.where(Booking.shop_id == db_user.shop_id)

    rows = list((await session.execute(
        query.order_by(Booking.booking_date, Booking.booking_time).limit(MAX_CARDS_PER_VIEW)
    )).all())
    if not rows:
        await message.answer(t(lang, "admin_no_pending"))
    else:
        await _send_booking_cards(message, rows, lang, include_status=False)

    users_query = (
        select(User)
        .join(Booking, Booking.user_id == User.tg_id)
        .where(User.role == "user")
    )
    if role == "admin":
        users_query = users_query.where(Booking.shop_id == db_user.shop_id)

    users = list((await session.scalars(
        users_query.distinct().order_by(User.full_name, User.tg_id)
    )).all())
    if users:
        lines = [f"• {user.full_name or '-'} — ID {user.tg_id}" for user in users]
        await _send_chunked_lines(message, t(lang, "admin_users_title"), lines)
    else:
        await message.answer(t(lang, "admin_users_empty"))


@router.message(ButtonText("btn_superadmin_panel"), HasRole("superadmin"))
async def superadmin_panel(message: Message, state: FSMContext, lang: str) -> None:
    await state.clear()
    await message.answer(t(lang, "sa_menu"), reply_markup=superadmin_kb(lang))
