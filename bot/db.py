from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from bot.models import Base


def make_session_factory(url: str) -> tuple[AsyncEngine, async_sessionmaker]:
    engine = create_async_engine(url)
    if str(engine.url).startswith("sqlite"):
        @event.listens_for(engine.sync_engine, "connect")
        def _set_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA busy_timeout=5000")
            cursor.close()
    return engine, async_sessionmaker(engine, expire_on_commit=False)


async def init_models(engine: AsyncEngine) -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        if str(engine.url).startswith("sqlite"):
            shop_columns = {row[1] for row in (await conn.execute(text("PRAGMA table_info(shops)"))).all()}
            if "maps_url" not in shop_columns:
                await conn.execute(text("ALTER TABLE shops ADD COLUMN maps_url VARCHAR(2048)"))
            if "weekly_off_day" not in shop_columns:
                await conn.execute(text("ALTER TABLE shops ADD COLUMN weekly_off_day INTEGER"))
            booking_columns = {row[1] for row in (await conn.execute(text("PRAGMA table_info(bookings)"))).all()}
            if "service_type" not in booking_columns:
                await conn.execute(text("ALTER TABLE bookings ADD COLUMN service_type VARCHAR(20) DEFAULT 'hair'"))
            if "duration_minutes" not in booking_columns:
                await conn.execute(text("ALTER TABLE bookings ADD COLUMN duration_minutes INTEGER DEFAULT 30"))
            if "reminder_sent" not in booking_columns:
                await conn.execute(text("ALTER TABLE bookings ADD COLUMN reminder_sent BOOLEAN NOT NULL DEFAULT 0"))
