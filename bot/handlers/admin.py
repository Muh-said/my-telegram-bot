from aiogram import Bot, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.callbacks import DecideCB
from bot.i18n import t
from bot.models import Booking, Shop, User
from bot.services import notify_customer, notify_shop_admins_booking_decision

router = Router(name="admin")


@router.callback_query(DecideCB.filter())
async def decide_booking(
    callback: CallbackQuery,
    bot: Bot,
    callback_data: DecideCB,
    session: AsyncSession,
    db_user: User,
    role: str,
    lang: str,
) -> None:
    if callback_data.action not in {"ok", "no"}:
        await callback.answer(t(lang, "invalid_action"), show_alert=True)
        return

    booking = await session.get(Booking, callback_data.booking_id)
    if booking is None:
        await callback.answer(t(lang, "shop_not_found"), show_alert=True)
        return

    allowed = role == "superadmin" or (role == "admin" and db_user.shop_id == booking.shop_id)
    if not allowed:
        await callback.answer(t(lang, "not_allowed"), show_alert=True)
        return
    if booking.status != "pending":
        await callback.answer(t(lang, "already_decided"), show_alert=True)
        return

    shop = await session.get(Shop, booking.shop_id)
    accepted = callback_data.action == "ok"
    booking.status = "accepted" if accepted else "rejected"
    await session.commit()

    await callback.answer(
        t(lang, "decided_ok" if accepted else "decided_no"),
        show_alert=False,
    )
    if shop is not None:
        await notify_customer(bot, session, booking, shop, accepted)
        await notify_shop_admins_booking_decision(bot, session, booking, shop, accepted)
    if isinstance(callback.message, Message):
        result = t(lang, "decided_ok" if accepted else "decided_no")
        try:
            await callback.message.edit_text(f"{callback.message.text or ''}\n\n{result} (#{booking.id})")
        except TelegramAPIError:
            pass
