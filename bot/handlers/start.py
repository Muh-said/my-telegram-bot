from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.callbacks import LangCB
from bot.config import Settings
from bot.i18n import LANGS, t
from bot.keyboards import lang_kb, main_menu_kb
from bot.models import User
from bot.services import welcome_text

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    state: FSMContext,
    db_user: User,
    settings: Settings,
    lang: str,
    lang_chosen: bool,
    role: str,
) -> None:
    await state.clear()
    if not lang_chosen:
        await message.answer(t(None, "choose_lang"), reply_markup=lang_kb())
        return
    await message.answer(
        welcome_text(lang, db_user.full_name or "", settings),
        reply_markup=main_menu_kb(lang, role),
    )


@router.callback_query(LangCB.filter())
async def set_language(
    callback: CallbackQuery,
    callback_data: LangCB,
    state: FSMContext,
    db_user: User,
    settings: Settings,
    role: str,
) -> None:
    code = callback_data.code
    if code not in LANGS:
        await callback.answer()
        return

    db_user.lang = code
    await state.clear()
    await callback.answer()
    if callback.message:
        await callback.message.answer(
            f"{t(code, 'lang_saved')}\n\n{welcome_text(code, db_user.full_name or '', settings)}",
            reply_markup=main_menu_kb(code, role),
        )
