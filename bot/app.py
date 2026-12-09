import hashlib
import asyncio
import logging
import os
import tempfile
from pathlib import Path
from typing import TextIO

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramNetworkError
from aiogram.fsm.storage.memory import MemoryStorage

from bot.config import load_settings
from bot.db import init_models, make_session_factory
from bot.handlers import admin, menu, start, superadmin, user
from bot.middlewares import ContextMiddleware
from bot.services import send_due_booking_reminders

_PROCESS_LOCK: TextIO | None = None


class ResilientAiohttpSession(AiohttpSession):
    def __init__(self) -> None:
        super().__init__(limit=10, timeout=45)
        self._connector_init["force_close"] = True

    async def make_request(self, bot: Bot, method, timeout: float | None = None):
        try:
            return await super().make_request(bot, method, timeout)
        except TelegramNetworkError:
            await self.close()
            self._should_reset_connector = True
            raise


class TelegramNetworkLogFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        if record.name == "aiogram.dispatcher" and message.startswith("Failed to fetch updates"):
            record.levelno = logging.INFO
            record.levelname = "INFO"
        return True


def acquire_process_lock(bot_token: str) -> bool:
    global _PROCESS_LOCK

    token_hash = hashlib.sha256(bot_token.encode("utf-8")).hexdigest()[:24]
    lock_path = Path(tempfile.gettempdir()) / f"barber-bot-{token_hash}.lock"
    lock_file = lock_path.open("a+", encoding="ascii")
    lock_file.seek(0, os.SEEK_END)
    if lock_file.tell() == 0:
        lock_file.write("0")
        lock_file.flush()
    lock_file.seek(0)

    try:
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        lock_file.close()
        return False

    _PROCESS_LOCK = lock_file
    return True


def release_process_lock() -> None:
    global _PROCESS_LOCK
    if _PROCESS_LOCK is not None:
        try:
            _PROCESS_LOCK.close()
        except OSError:
            pass
        _PROCESS_LOCK = None


async def start_health_server() -> web.AppRunner:
    app = web.Application()

    async def health(_request: web.Request) -> web.Response:
        return web.json_response({"status": "ok", "service": "barber_bot"})

    app.router.add_get("/", health)
    app.router.add_get("/health", health)

    port = int(os.getenv("PORT", "10000"))
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", port).start()
    logging.getLogger(__name__).info("Health server port %s da ishga tushdi.", port)
    return runner


async def booking_reminder_loop(bot: Bot, session_factory, settings) -> None:
    while True:
        try:
            await send_due_booking_reminders(bot, session_factory, settings)
        except Exception:
            logging.getLogger(__name__).exception("Bron eslatmalarini tekshirishda xato.")
        await asyncio.sleep(15)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    root_logger = logging.getLogger()
    for handler in root_logger.handlers:
        handler.addFilter(TelegramNetworkLogFilter())
    settings = load_settings()
    if not acquire_process_lock(settings.bot_token):
        logging.getLogger(__name__).info("Botning boshqa nusxasi ishlayapti; yangi nusxa ishga tushirilmadi.")
        return

    engine, session_factory = make_session_factory(settings.database_url)
    await init_models(engine)

    bot = Bot(token=settings.bot_token, session=ResilientAiohttpSession())
    dp = Dispatcher(storage=MemoryStorage())
    dp.update.outer_middleware(ContextMiddleware(session_factory, settings))

    # Order matters: menu buttons must be matched before FSM text handlers.
    dp.include_routers(
        start.router,
        menu.router,
        superadmin.router,
        admin.router,
        user.router,
    )

    await bot.delete_webhook(drop_pending_updates=True)
    health_runner = await start_health_server()
    reminder_task = asyncio.create_task(booking_reminder_loop(bot, session_factory, settings))
    try:
        await dp.start_polling(bot)
    except asyncio.CancelledError:
        await dp.stop_polling()
        raise
    finally:
        reminder_task.cancel()
        await asyncio.gather(reminder_task, return_exceptions=True)
        await health_runner.cleanup()
        await bot.session.close()
        await engine.dispose()
        release_process_lock()
