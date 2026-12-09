import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.callbacks import PartnerActionCB, SACB, SADeleteShopCB, SAShopCB, ShopHourCB
from bot.filters import ButtonText, HasRole
from bot.i18n import t
from bot.keyboards import (
    location_or_skip_kb,
    main_menu_kb,
    partner_remove_list_kb,
    sa_shops_kb,
    shop_delete_confirm_kb,
    shop_hours_kb,
)
from bot.models import Shop, User
from bot.services import is_google_maps_url
from bot.states import AddShopStates, AssignAdminStates, RemovePartnerStates, RemoveShopStates

log = logging.getLogger(__name__)
router = Router(name="superadmin")


async def _answer_callback_safely(callback: CallbackQuery) -> None:
    try:
        await callback.answer()
    except TelegramAPIError:
        pass


async def _edit_or_send(
    callback: CallbackQuery,
    bot: Bot,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> None:
    if isinstance(callback.message, Message):
        try:
            await callback.message.edit_text(text, reply_markup=reply_markup)
            return
        except TelegramAPIError:
            pass
    try:
        await bot.send_message(callback.from_user.id, text, reply_markup=reply_markup)
    except TelegramAPIError as exc:
        log.warning("Superadminga xabar yuborilmadi (%s): %s", callback.from_user.id, exc)


# ---------- add barbershop ----------

@router.callback_query(SACB.filter(F.action == "add_shop"), HasRole("superadmin"))
async def add_shop_start(callback: CallbackQuery, bot: Bot, state: FSMContext, lang: str) -> None:
    await state.clear()
    await state.set_state(AddShopStates.name)
    await _answer_callback_safely(callback)
    await _edit_or_send(callback, bot, t(lang, "sa_ask_name"))


@router.message(AddShopStates.name, F.text, HasRole("superadmin"))
async def add_shop_name(message: Message, state: FSMContext, lang: str) -> None:
    name = (message.text or "").strip()
    if not name:
        await message.answer(t(lang, "sa_ask_name"))
        return
    await state.update_data(name=name)
    await state.set_state(AddShopStates.address)
    await message.answer(t(lang, "sa_ask_address"))


@router.message(AddShopStates.address, F.text, HasRole("superadmin"))
async def add_shop_address(message: Message, state: FSMContext, lang: str) -> None:
    address = (message.text or "").strip()
    if not address:
        await message.answer(t(lang, "sa_ask_address"))
        return
    await state.update_data(address=address)
    await state.set_state(AddShopStates.district)
    await message.answer(t(lang, "sa_ask_district"))


@router.message(AddShopStates.district, F.text, HasRole("superadmin"))
async def add_shop_district(message: Message, state: FSMContext, lang: str) -> None:
    district = (message.text or "").strip()
    if not district:
        await message.answer(t(lang, "sa_ask_district"))
        return
    await state.update_data(district=district)
    await state.set_state(AddShopStates.open_hour)
    await message.answer(t(lang, "sa_ask_open_hour"), reply_markup=shop_hours_kb(0, 24))


@router.callback_query(AddShopStates.open_hour, ShopHourCB.filter(), HasRole("superadmin"))
async def add_shop_open_hour(
    callback: CallbackQuery,
    bot: Bot,
    callback_data: ShopHourCB,
    state: FSMContext,
    lang: str,
) -> None:
    if not 0 <= callback_data.hour <= 23:
        await callback.answer(t(lang, "sa_bad_hour"), show_alert=True)
        return
    await state.update_data(open_hour=callback_data.hour)
    await state.set_state(AddShopStates.close_hour)
    await _answer_callback_safely(callback)
    await _edit_or_send(
        callback,
        bot,
        t(lang, "sa_ask_close_hour"),
        reply_markup=shop_hours_kb(callback_data.hour + 1, 25),
    )


@router.callback_query(AddShopStates.close_hour, ShopHourCB.filter(), HasRole("superadmin"))
async def add_shop_close_hour(
    callback: CallbackQuery,
    bot: Bot,
    callback_data: ShopHourCB,
    state: FSMContext,
    lang: str,
) -> None:
    data = await state.get_data()
    open_hour = data.get("open_hour")
    if open_hour is None or not int(open_hour) < callback_data.hour <= 24:
        await callback.answer(t(lang, "sa_close_after_open"), show_alert=True)
        return
    await state.update_data(close_hour=callback_data.hour)
    await state.set_state(AddShopStates.location)
    await _answer_callback_safely(callback)
    if isinstance(callback.message, Message):
        try:
            await callback.message.delete()
        except TelegramAPIError:
            pass
    await bot.send_message(callback.from_user.id, t(lang, "sa_ask_location"), reply_markup=location_or_skip_kb(lang))


@router.message(AddShopStates.location, ButtonText("btn_send_maps_link"), HasRole("superadmin"))
async def add_shop_maps_link_prompt(message: Message, lang: str) -> None:
    await message.answer(t(lang, "sa_ask_maps_url"))


@router.message(AddShopStates.location, ButtonText("btn_skip"), HasRole("superadmin"))
async def add_shop_skip(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
    lang: str,
    role: str,
) -> None:
    await _save_added_shop(message, state, session, lang, role)


@router.message(AddShopStates.location, F.text, HasRole("superadmin"))
async def add_shop_maps_link(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
    lang: str,
    role: str,
) -> None:
    maps_url = (message.text or "").strip()
    if not is_google_maps_url(maps_url):
        await message.answer(t(lang, "sa_bad_maps_url"), reply_markup=location_or_skip_kb(lang))
        return
    await _save_added_shop(message, state, session, lang, role, maps_url=maps_url)


@router.message(AddShopStates.location, F.location, HasRole("superadmin"))
async def add_shop_finish(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
    lang: str,
    role: str,
) -> None:
    await _save_added_shop(message, state, session, lang, role)


async def _save_added_shop(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
    lang: str,
    role: str,
    maps_url: str | None = None,
) -> None:
    data = await state.get_data()
    name = (data.get("name") or "").strip()
    address = (data.get("address") or "").strip()
    open_hour = data.get("open_hour")
    close_hour = data.get("close_hour")
    if not name or not address or open_hour is None or close_hour is None:
        await state.clear()
        await message.answer(t(lang, "invalid_action"), reply_markup=main_menu_kb(lang, role))
        return

    latitude = longitude = None
    if message.location:
        latitude, longitude = message.location.latitude, message.location.longitude

    shop = Shop(
        name=name,
        category="barber",
        address=address,
        district=(data.get("district") or "").strip(),
        maps_url=maps_url,
        latitude=latitude,
        longitude=longitude,
        open_hour=int(open_hour),
        close_hour=int(close_hour),
    )
    session.add(shop)
    await session.commit()
    await session.refresh(shop)
    await state.clear()
    await message.answer(
        t(lang, "sa_shop_added", name=shop.name, id=shop.id),
        reply_markup=main_menu_kb(lang, role),
    )


# ---------- remove barbershop ----------

@router.callback_query(SACB.filter(F.action == "remove_shop"), HasRole("superadmin"))
async def remove_shop_start(
    callback: CallbackQuery,
    bot: Bot,
    state: FSMContext,
    session: AsyncSession,
    lang: str,
) -> None:
    shops = list((await session.scalars(
        select(Shop)
        .where(Shop.is_active.is_(True), Shop.category == "barber")
        .order_by(Shop.name)
    )).all())
    await state.clear()
    await _answer_callback_safely(callback)
    if not shops:
        await _edit_or_send(callback, bot, t(lang, "sa_no_shops"))
        return

    await state.set_state(RemoveShopStates.shop)
    await _edit_or_send(callback, bot, t(lang, "sa_choose_shop_delete"), reply_markup=sa_shops_kb(shops))


@router.callback_query(RemoveShopStates.shop, SAShopCB.filter(), HasRole("superadmin"))
async def remove_shop_selected(
    callback: CallbackQuery,
    bot: Bot,
    callback_data: SAShopCB,
    state: FSMContext,
    session: AsyncSession,
    lang: str,
) -> None:
    shop = await session.get(Shop, callback_data.shop_id)
    if shop is None or shop.category != "barber" or not shop.is_active:
        await callback.answer(t(lang, "sa_no_shops"), show_alert=True)
        await state.clear()
        return

    await state.update_data(remove_shop_id=shop.id)
    await state.set_state(RemoveShopStates.confirm)
    await _answer_callback_safely(callback)
    await _edit_or_send(
        callback,
        bot,
        t(lang, "sa_confirm_shop_delete", name=shop.name),
        reply_markup=shop_delete_confirm_kb(lang, shop.id),
    )


@router.callback_query(RemoveShopStates.confirm, SADeleteShopCB.filter(), HasRole("superadmin"))
async def remove_shop_confirm(
    callback: CallbackQuery,
    bot: Bot,
    callback_data: SADeleteShopCB,
    state: FSMContext,
    session: AsyncSession,
    lang: str,
) -> None:
    if callback_data.action not in {"confirm", "cancel"}:
        await callback.answer(t(lang, "not_allowed"), show_alert=True)
        return

    shop = await session.get(Shop, callback_data.shop_id)
    data = await state.get_data()
    if shop is None or not shop.is_active or data.get("remove_shop_id") != callback_data.shop_id:
        await state.clear()
        await callback.answer(t(lang, "sa_no_shops"), show_alert=True)
        return

    await _answer_callback_safely(callback)
    await state.clear()
    if callback_data.action == "cancel":
        await _edit_or_send(callback, bot, t(lang, "sa_shop_delete_cancelled"))
        return

    admins = list((await session.scalars(
        select(User).where(User.role == "admin", User.shop_id == shop.id)
    )).all())
    for admin in admins:
        admin.role = "user"
        admin.shop_id = None
    shop.is_active = False
    await session.commit()

    await _edit_or_send(callback, bot, t(lang, "sa_shop_deleted", name=shop.name))


# ---------- remove partner ----------

@router.callback_query(SACB.filter(F.action == "remove_partner"), HasRole("superadmin"))
async def remove_partner_start(
    callback: CallbackQuery,
    bot: Bot,
    state: FSMContext,
    session: AsyncSession,
    lang: str,
) -> None:
    shops = list((await session.scalars(
        select(Shop)
        .where(Shop.is_active.is_(True), Shop.category == "barber")
        .order_by(Shop.name)
    )).all())
    await state.clear()
    await _answer_callback_safely(callback)
    if not shops:
        await _edit_or_send(callback, bot, t(lang, "sa_no_shops"))
        return

    await state.set_state(RemovePartnerStates.shop)
    await _edit_or_send(callback, bot, t(lang, "sa_remove_choose_shop"), reply_markup=sa_shops_kb(shops))


@router.callback_query(RemovePartnerStates.shop, SAShopCB.filter(), HasRole("superadmin"))
async def remove_partner_shop(
    callback: CallbackQuery,
    bot: Bot,
    callback_data: SAShopCB,
    state: FSMContext,
    session: AsyncSession,
    lang: str,
) -> None:
    shop = await session.get(Shop, callback_data.shop_id)
    if shop is None or shop.category != "barber" or not shop.is_active:
        await callback.answer(t(lang, "sa_no_shops"), show_alert=True)
        await state.clear()
        return

    partners = list((await session.scalars(
        select(User)
        .where(User.role == "admin", User.shop_id == shop.id)
        .order_by(User.full_name, User.tg_id)
    )).all())
    await _answer_callback_safely(callback)
    if not partners:
        await state.clear()
        await _edit_or_send(callback, bot, t(lang, "sa_remove_no_partners"))
        return

    await state.update_data(remove_shop_id=shop.id)
    await state.set_state(RemovePartnerStates.partners)
    await _edit_or_send(
        callback,
        bot,
        t(lang, "partner_manage_list"),
        reply_markup=partner_remove_list_kb(partners, lang),
    )


@router.callback_query(PartnerActionCB.filter(), HasRole("superadmin"))
async def partner_action(
    callback: CallbackQuery,
    bot: Bot,
    callback_data: PartnerActionCB,
    state: FSMContext,
    session: AsyncSession,
    lang: str,
) -> None:
    if callback_data.action not in {"inspect", "delete"}:
        await callback.answer(t(lang, "invalid_action"), show_alert=True)
        return

    partner = await session.get(User, callback_data.partner_id)
    if partner is None or partner.role != "admin":
        await callback.answer(t(lang, "partner_remove_empty"), show_alert=True)
        return

    shop = await session.get(Shop, partner.shop_id) if partner.shop_id else None
    if callback_data.action == "inspect":
        text = t(
            lang,
            "sa_partner_inspect",
            name=partner.full_name or "—",
            uid=partner.tg_id,
            shop=shop.name if shop else "—",
            category=t(lang, "btn_cat_barber"),
        )
        await _answer_callback_safely(callback)
        await _edit_or_send(callback, bot, text)
        return

    name = partner.full_name or "—"
    partner.role = "user"
    partner.shop_id = None
    await session.commit()
    await _answer_callback_safely(callback)
    await _edit_or_send(callback, bot, t(lang, "sa_partner_removed", name=name, uid=partner.tg_id))
    await state.clear()


# ---------- assign admin ----------

@router.callback_query(SACB.filter(F.action == "assign"), HasRole("superadmin"))
async def assign_start(
    callback: CallbackQuery,
    bot: Bot,
    state: FSMContext,
    session: AsyncSession,
    lang: str,
) -> None:
    shops = list((await session.scalars(
        select(Shop)
        .where(Shop.is_active.is_(True), Shop.category == "barber")
        .order_by(Shop.name)
    )).all())
    await state.clear()
    await _answer_callback_safely(callback)
    if not shops:
        await _edit_or_send(callback, bot, t(lang, "sa_no_shops"))
        return

    await state.set_state(AssignAdminStates.shop)
    await _edit_or_send(callback, bot, t(lang, "sa_choose_shop"), reply_markup=sa_shops_kb(shops))


@router.callback_query(AssignAdminStates.shop, SAShopCB.filter(), HasRole("superadmin"))
async def assign_shop_selected(
    callback: CallbackQuery,
    bot: Bot,
    callback_data: SAShopCB,
    state: FSMContext,
    session: AsyncSession,
    lang: str,
) -> None:
    shop = await session.get(Shop, callback_data.shop_id)
    if shop is None or not shop.is_active or shop.category != "barber":
        await callback.answer(t(lang, "sa_no_shops"), show_alert=True)
        await state.clear()
        return

    await state.update_data(partner_shop_id=shop.id)
    await state.set_state(AssignAdminStates.admin_id)
    await _answer_callback_safely(callback)
    await _edit_or_send(callback, bot, t(lang, "sa_ask_admin_id"))


@router.message(AssignAdminStates.admin_id, F.text, HasRole("superadmin"))
async def assign_got_id(message: Message, bot: Bot, state: FSMContext, session: AsyncSession, lang: str) -> None:
    raw = (message.text or "").strip()
    if not raw.isdigit() or int(raw) <= 0:
        await message.answer(t(lang, "sa_bad_id"))
        return

    data = await state.get_data()
    admin_id = int(raw)
    partner_shop_id = data.get("partner_shop_id")

    if partner_shop_id is None:
        await state.clear()
        await message.answer(t(lang, "sa_no_shops"))
        return

    shop = await session.get(Shop, partner_shop_id)
    if shop is None or not shop.is_active or shop.category != "barber":
        await state.clear()
        await message.answer(t(lang, "sa_no_shops"))
        return

    user = await session.get(User, admin_id)
    if user is None:
        user = User(tg_id=admin_id, full_name="")
        session.add(user)
    user.role = "admin"
    user.shop_id = shop.id
    await session.commit()
    await state.clear()

    await message.answer(t(lang, "sa_admin_assigned", uid=admin_id, shop=shop.name))
    try:
        await bot.send_message(admin_id, t(user.lang, "sa_admin_welcome", shop=shop.name))
    except TelegramAPIError as exc:
        log.warning("Yangi adminga xabar yuborilmadi (%s): %s", admin_id, exc)
        await message.answer(t(lang, "sa_admin_welcome_failed"))
