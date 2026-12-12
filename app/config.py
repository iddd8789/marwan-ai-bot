"""Reads and validates the bot configuration from the environment."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"

load_dotenv(ENV_FILE)


class ConfigError(RuntimeError):
    """The bot cannot start because something in the setup is missing."""


def _env(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()


def _env_int(name: str, default: int | None = None) -> int | None:
    raw = _env(name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a number, got: {raw!r}") from exc


@dataclass(frozen=True)
class Config:
    bot_token: str
    gemini_api_key: str
    owner_id: int | None
    bot_name: str
    default_model: str
    fallback_model: str
    db_path: Path
    default_language: str
    timezone: str
    log_level: str
    port: int | None
    support_link: str
    gist_id: str = ""
    github_token: str = ""
    backup_interval_minutes: int = 15

    @property
    def data_dir(self) -> Path:
        return self.db_path.parent

    @property
    def log_dir(self) -> Path:
        return self.data_dir / "logs"


def load_config() -> Config:
    """Build the config object, or raise ConfigError with a readable message."""
    token = _env("BOT_TOKEN")
    api_key = _env("GEMINI_API_KEY")

    missing: list[str] = []
    if not token:
        missing.append("BOT_TOKEN")
    if not api_key:
        missing.append("GEMINI_API_KEY")
    if missing:
        raise ConfigError(
            "ناقص في ملف .env: " + ", ".join(missing) + "\n"
            "انسخ .env.example لملف اسمه .env وحط القيم.\n"
            "Missing values in .env: " + ", ".join(missing)
        )

    if ":" not in token:
        raise ConfigError(
            "BOT_TOKEN شكله غلط. لازم يكون زي 123456789:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx\n"
            "هاته من @BotFather على تليجرام (زرار API Token)."
        )

    if len(api_key) < 20:
        raise ConfigError(
            "GEMINI_API_KEY شكله قصير أوي. هاته من https://aistudio.google.com/apikey"
        )

    db_path = Path(_env("DB_PATH", "data/bot.db"))
    if not db_path.is_absolute():
        db_path = BASE_DIR / db_path

    return Config(
        bot_token=token,
        gemini_api_key=api_key,
        owner_id=_env_int("OWNER_ID"),
        bot_name=_env("BOT_NAME", "MARWAN AI"),
        default_model=_env("GEMINI_MODEL", "gemini-4-hydrogen"),
        fallback_model=_env("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite"),
        db_path=db_path,
        default_language=_env("DEFAULT_LANGUAGE", "ar") or "ar",
        timezone=_env("TIMEZONE", "Africa/Cairo") or "Africa/Cairo",
        log_level=_env("LOG_LEVEL", "INFO") or "INFO",
        port=_env_int("PORT"),
        support_link=_env("SUPPORT_LINK"),
        gist_id=_env("GIST_ID"),
        github_token=_env("GITHUB_TOKEN"),
        backup_interval_minutes=max(_env_int("BACKUP_INTERVAL_MINUTES", 15) or 15, 5),
    )
