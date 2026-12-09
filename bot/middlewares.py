from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update
from sqlalchemy.ext.asyncio import async_sessionmaker

from bot.config import Settings
from bot.i18n import DEFAULT_LANG
from bot.models import User


class ContextMiddleware(BaseMiddleware):
    """Opens a DB session per update, loads/creates the user, and injects
    session, db_user, role, lang, lang_chosen and settings into handlers."""

    def __init__(self, session_factory: async_sessionmaker, settings: Settings) -> None:
        self.session_factory = session_factory
        self.settings = settings

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user = data.get("event_from_user")
        if tg_user is None and isinstance(event, Update):
            tg_user = getattr(event.event, "from_user", None)
        if tg_user is None:
            return await handler(event, data)

        async with self.session_factory() as session:
            user = await session.get(User, tg_user.id)
            if user is None:
                user = User(tg_id=tg_user.id, full_name=tg_user.full_name or "")
                session.add(user)
                await session.commit()
            elif tg_user.full_name and user.full_name != tg_user.full_name:
                user.full_name = tg_user.full_name
                await session.commit()

            role = "superadmin" if tg_user.id in self.settings.super_admin_ids else user.role
            data.update(
                session=session,
                db_user=user,
                role=role,
                lang=user.lang or DEFAULT_LANG,
                lang_chosen=user.lang is not None,
                settings=self.settings,
            )
            try:
                result = await handler(event, data)
            except Exception:
                await session.rollback()
                raise
            if session.new or session.dirty or session.deleted:
                await session.commit()
            return result
