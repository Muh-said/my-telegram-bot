from calendar import monthrange
from datetime import date, datetime

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.callbacks import (
    BookingServiceCB,
    DayCB,
    MonthCB,
    ShopCB,
    TimeCB,
)
from bot.config import Settings
from bot.i18n import t
from bot.keyboards import (
    booking_service_kb,
    days_kb,
    main_menu_kb,
    months_kb,
    shops_list_kb,
    times_kb,
)
from bot.models import Shop, User
from bot.services import (
    SERVICE_DURATIONS,
    booking_window,
    create_booking,
    find_shops_by_address,
    free_slots_range,
    is_http_url,
    notify_shop_admins,
    service_label,
    shops_by_category,
)
from bot.states import BookingStates

router = Router(name="user")
MAX_SHOPS_SHOWN = 20


async def delete_selection_message(callback: CallbackQuery) -> None:
    if not isinstance(callback.message, Message):
        return
    try:
        await callback.message.delete()
    except TelegramBadRequest:
        pass


async def _get_active_shop(session: AsyncSession, shop_id: int) -> Shop | None:
    shop = await session.get(Shop, shop_id)
    if shop is None or not shop.is_active:
        return None
    return shop


async def _expire_session(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.clear()
    await callback.answer(t(lang, "session_expired"), show_alert=True)
    await delete_selection_message(callback)


# ---------- address -> shop -> service -> month -> day -> time ----------

@router.message(BookingStates.await_address, F.text)
async def got_address(message: Message, state: FSMContext, session: AsyncSession, settings: Settings, lang: str) -> None:
    data = await state.get_data()
    service = data.get("service", "barber")

    text = (message.text or "").strip()
    if len(text) < 3:
        await message.answer(t(lang, "address_too_short"))
        return

    shops = await find_shops_by_address(session, service, text, settings)
    if not shops:
        has_any = bool(await shops_by_category(session, service))
        await message.answer(t(lang, "no_shops_in_district_retry" if has_any else "no_shops_at_all_retry"))
        await state.set_state(BookingStates.await_address)
        await state.update_data(service=service)
        return

    shown_shops = shops[:MAX_SHOPS_SHOWN]
    await state.set_state(BookingStates.await_shop)
    shop_cards: list[str] = []
    for shop in shown_shops:
        has_map_link = is_http_url(shop.maps_url) or is_http_url(shop.address)
        address = t(lang, "shop_map_link_label") if has_map_link else (shop.address or "—")
        shop_cards.append(t(
            lang,
            "shop_result",
            name=shop.name,
            district=shop.district or "—",
            address=address,
            open=f"{shop.open_hour:02d}:00",
            close=f"{shop.close_hour:02d}:00",
        ))
    await message.answer(
        f"{t(lang, 'shops_found')}\n\n" + "\n\n".join(shop_cards),
        reply_markup=shops_list_kb(shown_shops, lang),
    )


@router.callback_query(BookingStates.await_shop, ShopCB.filter())
async def shop_selected(
    callback: CallbackQuery,
    callback_data: ShopCB,
    session: AsyncSession,
    state: FSMContext,
    lang: str,
) -> None:
    await callback.answer()
    await delete_selection_message(callback)
    if not isinstance(callback.message, Message):
        return

    shop = await _get_active_shop(session, callback_data.shop_id)
    if shop is None:
        await state.clear()
        await callback.message.answer(t(lang, "shop_not_found"))
        return

    await state.update_data(shop_id=shop.id)
    await state.set_state(BookingStates.await_service)
    await callback.message.answer(t(lang, "choose_service"), reply_markup=booking_service_kb(lang, shop.id))


@router.callback_query(BookingStates.await_service, BookingServiceCB.filter())
async def booking_service_selected(
    callback: CallbackQuery,
    callback_data: BookingServiceCB,
    state: FSMContext,
    session: AsyncSession,
    settings: Settings,
    lang: str,
) -> None:
    data = await state.get_data()
    expected_shop_id = data.get("shop_id")
    if expected_shop_id != callback_data.shop_id or callback_data.kind not in SERVICE_DURATIONS:
        await _expire_session(callback, state, lang)
        return

    await callback.answer()
    await delete_selection_message(callback)
    if not isinstance(callback.message, Message):
        return

    shop = await _get_active_shop(session, callback_data.shop_id)
    if shop is None:
        await state.clear()
        await callback.message.answer(t(lang, "shop_not_found"))
        return

    duration = SERVICE_DURATIONS[callback_data.kind]
    start, end = booking_window(settings)
    free = await free_slots_range(session, shop, start, end, settings, duration)
    months = sorted({f"{day:%Y-%m}" for day, slots in free.items() if slots})
    if not months:
        await state.clear()
        await callback.message.answer(t(lang, "no_free_days"))
        return

    await state.update_data(
        service="barber",
        shop_id=shop.id,
        service_type=callback_data.kind,
        duration_minutes=duration,
    )
    await state.set_state(BookingStates.await_month)
    await callback.message.answer(t(lang, "choose_month"), reply_markup=months_kb(shop.id, months))


@router.callback_query(BookingStates.await_month, MonthCB.filter())
async def month_selected(
    callback: CallbackQuery,
    callback_data: MonthCB,
    session: AsyncSession,
    settings: Settings,
    state: FSMContext,
    lang: str,
) -> None:
    data = await state.get_data()
    if data.get("shop_id") != callback_data.shop_id or data.get("service_type") not in SERVICE_DURATIONS:
        await _expire_session(callback, state, lang)
        return

    try:
        year_str, month_str = callback_data.ym.split("-", 1)
        year, month = int(year_str), int(month_str)
        start = date(year, month, 1)
        end = date(year, month, monthrange(year, month)[1])
    except ValueError:
        await callback.answer(t(lang, "invalid_action"), show_alert=True)
        return

    await callback.answer()
    await delete_selection_message(callback)
    if not isinstance(callback.message, Message):
        return

    shop = await _get_active_shop(session, callback_data.shop_id)
    if shop is None:
        await state.clear()
        await callback.message.answer(t(lang, "shop_not_found"))
        return

    window_start, window_end = booking_window(settings)
    start, end = max(start, window_start), min(end, window_end)
    if start > end:
        await state.clear()
        await callback.message.answer(t(lang, "no_free_days"))
        return

    duration_minutes = SERVICE_DURATIONS[data["service_type"]]
    free = await free_slots_range(session, shop, start, end, settings, duration_minutes)
    days = [d for d, slots in free.items() if slots]
    if not days:
        await state.clear()
        await callback.message.answer(t(lang, "no_free_days"))
        return

    await state.set_state(BookingStates.await_day)
    await callback.message.answer(t(lang, "choose_day"), reply_markup=days_kb(shop.id, days))


@router.callback_query(BookingStates.await_day, DayCB.filter())
async def day_selected(
    callback: CallbackQuery,
    callback_data: DayCB,
    session: AsyncSession,
    settings: Settings,
    state: FSMContext,
    lang: str,
) -> None:
    data = await state.get_data()
    if data.get("shop_id") != callback_data.shop_id or data.get("service_type") not in SERVICE_DURATIONS:
        await _expire_session(callback, state, lang)
        return

    try:
        day = date.fromisoformat(callback_data.day)
    except ValueError:
        await callback.answer(t(lang, "invalid_action"), show_alert=True)
        return

    await callback.answer()
    await delete_selection_message(callback)
    if not isinstance(callback.message, Message):
        return

    shop = await _get_active_shop(session, callback_data.shop_id)
    if shop is None:
        await state.clear()
        await callback.message.answer(t(lang, "shop_not_found"))
        return

    window_start, window_end = booking_window(settings)
    if not window_start <= day <= window_end:
        await state.clear()
        await callback.message.answer(t(lang, "no_free_slots"))
        return

    duration_minutes = SERVICE_DURATIONS[data["service_type"]]
    free = (await free_slots_range(session, shop, day, day, settings, duration_minutes)).get(day, [])
    if not free:
        await state.clear()
        await callback.message.answer(t(lang, "no_free_slots"))
        return

    await state.set_state(BookingStates.await_time)
    await callback.message.answer(
        t(lang, "choose_time", day=f"{day:%d.%m.%Y}"),
        reply_markup=times_kb(shop.id, day, free),
    )


@router.callback_query(BookingStates.await_time, TimeCB.filter())
async def time_selected(
    callback: CallbackQuery,
    bot: Bot,
    callback_data: TimeCB,
    session: AsyncSession,
    db_user: User,
    settings: Settings,
    state: FSMContext,
    lang: str,
) -> None:
    data = await state.get_data()
    service_type = data.get("service_type")
    if data.get("shop_id") != callback_data.shop_id or service_type not in SERVICE_DURATIONS:
        await _expire_session(callback, state, lang)
        return

    try:
        day = date.fromisoformat(callback_data.day)
        slot = datetime.strptime(callback_data.hhmm, "%H%M").time()
    except ValueError:
        await callback.answer(t(lang, "invalid_action"), show_alert=True)
        return

    await callback.answer()
    await delete_selection_message(callback)
    if not isinstance(callback.message, Message):
        return

    shop = await _get_active_shop(session, callback_data.shop_id)
    if shop is None:
        await state.clear()
        await callback.message.answer(t(lang, "shop_not_found"))
        return

    duration_minutes = SERVICE_DURATIONS[service_type]
    booking = await create_booking(
        session,
        db_user.tg_id,
        db_user.full_name or str(db_user.tg_id),
        shop,
        day,
        slot,
        settings,
        service_type,
        duration_minutes,
    )
    if booking is None:
        remaining = (await free_slots_range(session, shop, day, day, settings, duration_minutes)).get(day, [])
        if remaining:
            await callback.message.answer(
                f"{t(lang, 'slot_taken')}\n{t(lang, 'choose_time', day=f'{day:%d.%m.%Y}')}",
                reply_markup=times_kb(shop.id, day, remaining),
            )
        else:
            await state.clear()
            await callback.message.answer(t(lang, "no_free_slots"))
        return

    await callback.message.answer(
        f"{t(lang, 'booking_created', shop=shop.name, date=f'{day:%d.%m.%Y}', time=f'{slot:%H:%M}')}\n"
        f"{service_label(lang, service_type)}"
    )
    await state.clear()
    await notify_shop_admins(bot, session, settings, booking, shop)


@router.callback_query(ShopCB.filter())
@router.callback_query(BookingServiceCB.filter())
@router.callback_query(MonthCB.filter())
@router.callback_query(DayCB.filter())
@router.callback_query(TimeCB.filter())
async def expired_booking_callback(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await _expire_session(callback, state, lang)


# ---------- fallback (must stay last) ----------

@router.message()
async def fallback(message: Message, role: str, lang: str) -> None:
    await message.answer(t(lang, "use_menu"), reply_markup=main_menu_kb(lang, role))
