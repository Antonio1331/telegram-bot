"""Конфигурация приложения. Все секреты берутся из переменных окружения."""
import os

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
# Максимальная длина ответа Gemini в символах (экономия токенов).
GEMINI_MAX_REPLY_CHARS = int(os.getenv("GEMINI_MAX_REPLY_CHARS", "300"))
# Запасная модель на случай перегрузки основной (503). Пусто = не использовать.
GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "")
DATABASE_URL = os.getenv("DATABASE_URL", "")

_allowed = os.getenv("ALLOWED_USER_IDS", "").strip()
ALLOWED_USER_IDS = (
    {int(x) for x in _allowed.split(",") if x.strip()} if _allowed else None
)

_admins = os.getenv("ADMIN_USER_IDS", "").strip()
ADMIN_USER_IDS = (
    {int(x) for x in _admins.split(",") if x.strip()} if _admins else set()
)

DEFAULT_TIMEZONE = os.getenv("DEFAULT_TIMEZONE", "Europe/Moscow")
MORNING_HOUR = int(os.getenv("MORNING_HOUR", "8"))
EVENING_HOUR = int(os.getenv("EVENING_HOUR", "21"))
WEEKLY_HOUR = int(os.getenv("WEEKLY_HOUR", "18"))
INACTIVITY_DAYS = int(os.getenv("INACTIVITY_DAYS", "2"))
MAX_HISTORY_MESSAGES = int(os.getenv("MAX_HISTORY_MESSAGES", "5"))


def validate_config() -> None:
    """Проверяет наличие обязательных настроек перед запуском."""
    missing = []
    if not BOT_TOKEN:
        missing.append("BOT_TOKEN")
    if not GEMINI_API_KEY:
        missing.append("GEMINI_API_KEY")
    if not DATABASE_URL:
        missing.append("DATABASE_URL")
    if missing:
        raise RuntimeError(
            "Отсутствуют обязательные переменные окружения: " + ", ".join(missing)
        )
