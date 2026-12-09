import os
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    bot_token: str
    super_admin_ids: frozenset[int]
    database_url: str
    timezone: str
    slot_minutes: int
    booking_days_ahead: int
    groq_api_key: str
    groq_model: str


def _parse_positive_int(name: str, default: str) -> int:
    raw = os.getenv(name, default).strip()
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} butun son bo'lishi kerak: {raw!r}") from exc
    if value <= 0:
        raise RuntimeError(f"{name} 0 dan katta bo'lishi kerak: {value}")
    return value


def _resolve_database_url(raw_url: str) -> str:
    sqlite_prefix = "sqlite+aiosqlite:///"
    if raw_url.startswith(sqlite_prefix):
        db_part = raw_url[len(sqlite_prefix):]
        if db_part and db_part != ":memory:" and not Path(db_part).is_absolute():
            return f"{sqlite_prefix}{(BASE_DIR / db_part).as_posix()}"
    return raw_url


def load_settings() -> Settings:
    env_path = BASE_DIR / ".env"
    if env_path.exists():
        load_dotenv(env_path)
    else:
        load_dotenv()

    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN .env faylida ko'rsatilmagan.")

    raw_ids = os.getenv("SUPER_ADMIN_IDS", "")
    parsed_ids: list[int] = []
    for item in raw_ids.replace(" ", "").split(","):
        if not item:
            continue
        try:
            uid = int(item)
        except ValueError as exc:
            raise RuntimeError(f"SUPER_ADMIN_IDS noto'g'ri ID: {item!r}") from exc
        if uid <= 0:
            raise RuntimeError(f"SUPER_ADMIN_IDS musbat bo'lishi kerak: {uid}")
        parsed_ids.append(uid)

    timezone = os.getenv("TIMEZONE", "Asia/Tashkent").strip() or "Asia/Tashkent"
    try:
        ZoneInfo(timezone)
    except ZoneInfoNotFoundError as exc:
        raise RuntimeError(f"TIMEZONE noto'g'ri: {timezone!r}") from exc

    database_url = _resolve_database_url(
        os.getenv("DATABASE_URL", "sqlite+aiosqlite:///barber.db").strip()
    )

    return Settings(
        bot_token=token,
        super_admin_ids=frozenset(parsed_ids),
        database_url=database_url,
        timezone=timezone,
        slot_minutes=_parse_positive_int("SLOT_MINUTES", "30"),
        booking_days_ahead=_parse_positive_int("BOOKING_DAYS_AHEAD", "60"),
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
        groq_model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip() or "openai/gpt-oss-20b",
    )
