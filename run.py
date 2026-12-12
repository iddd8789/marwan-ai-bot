"""Start MARWAN AI.

    python run.py
"""

from __future__ import annotations

import asyncio
import logging
import sys
import time
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from telegram import BotCommand, BotCommandScopeChat, BotCommandScopeDefault, Update
from telegram.error import Conflict, InvalidToken
from telegram.ext import Application

from app import __version__
from app.ai.gemini import AIError, GeminiService
from app.config import Config, ConfigError, load_config
from app.db import Database
from app.handlers import register_all
from app.services import build_services
from app.services.durability import GistStore, restore_on_boot, run_backup

USER_COMMANDS = [
    ("start", "بدء البوت"),
    ("menu", "القائمة الرئيسية"),
    ("new", "محادثة جديدة"),
    ("history", "سجل المحادثات"),
    ("fav", "المفضلة"),
    ("settings", "الإعدادات"),
    ("persona", "تغيير الشخصية"),
    ("language", "لغة البوت"),
    ("regen", "إعادة توليد آخر رد"),
    ("continue", "إكمال آخر رد"),
    ("shorten", "اختصار آخر رد"),
    ("explain", "شرح آخر رد"),
    ("copy", "نسخ آخر رد"),
    ("save", "حفظ آخر رد"),
    ("help", "مساعدة"),
    ("about", "عن البوت"),
]

ADMIN_COMMANDS = [
    ("admin", "لوحة التحكم (للمالك)"),
    ("stats", "إحصائيات (للمالك)"),
    ("users", "المستخدمين (للمالك)"),
    ("user", "بيانات مستخدم (للمالك)"),
    ("ban", "حظر مستخدم (للمالك)"),
    ("unban", "فك الحظر (للمالك)"),
    ("maintenance", "وضع الصيانة (للمالك)"),
    ("unmaintenance", "إلغاء الصيانة (للمالك)"),
    ("model", "الموديل (للمالك)"),
    ("setmodel", "تغيير الموديل (للمالك)"),
    ("features", "المميزات (للمالك)"),
    ("logs", "الأخطاء (للمالك)"),
    ("broadcast", "إذاعة للمستخدمين (للمالك)"),
    ("backup", "نسخة احتياطية (للمالك)"),
    ("restore", "استعادة نسخة (للمالك)"),
    ("restart", "إعادة تشغيل (للمالك)"),
    ("aisettings", "إعدادات الذكاء الاصطناعي (للمالك)"),
    ("admins", "المشرفين (للمالك)"),
    ("addadmin", "إضافة مشرف (للمالك)"),
    ("removeadmin", "حذف مشرف (للمالك)"),
    ("adminlog", "سجل الإدارة (للمالك)"),
    ("helpadmin", "أوامر الإدارة (للمالك)"),
]

DESCRIPTION = (
    "MARWAN AI مساعد ذكاء اصطناعي على تليجرام مبني على Google Gemini: "
    "محادثة، تحليل صور، قراءة ملفات PDF و Word، رسائل صوتية، ترجمة وكتابة وبرمجة. "
    "ابعت رسالتك وأنا أرد."
)
SHORT_DESCRIPTION = "مساعد ذكي على Gemini: محادثة، صور، ملفات، فويس، ترجمة وكتابة."

logger = logging.getLogger("marwan_ai")


def setup_logging(config: Config) -> None:
    config.log_dir.mkdir(parents=True, exist_ok=True)
    level = getattr(logging, config.log_level.upper(), logging.INFO)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    file_handler = logging.FileHandler(config.log_dir / "bot.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    logging.basicConfig(level=level, handlers=[console, file_handler], force=True)
    logging.getLogger("httpx").setLevel(logging.WARNING)


def start_health_server(port: int) -> None:
    """Render (and other hosts) need an open port; polling bots otherwise look dead."""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802 - stdlib naming
            body = b"MARWAN AI is running"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args: object) -> None:
            return

    server = HTTPServer(("0.0.0.0", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    logger.info("Health server on port %s", port)


async def _configure_bot(application: Application) -> None:
    """Public menu gets user commands only; the owner gets admin commands in their own chat."""
    try:
        await _apply_menus(application)
    except Exception:
        logger.warning("could not update the bot menus this time", exc_info=True)


async def _apply_menus(application: Application) -> None:
    bot = application.bot
    user_commands = [BotCommand(name, desc) for name, desc in USER_COMMANDS]
    admin_commands = [BotCommand(name, desc) for name, desc in USER_COMMANDS + ADMIN_COMMANDS]

    await bot.set_my_commands(user_commands, scope=BotCommandScopeDefault())
    try:
        await bot.set_my_description(DESCRIPTION)
        await bot.set_my_short_description(SHORT_DESCRIPTION)
    except Exception:
        logger.warning("could not set the bot description", exc_info=True)

    owner = application.bot_data["services"].config.owner_id
    if owner:
        try:
            await bot.set_my_commands(admin_commands, scope=BotCommandScopeChat(chat_id=owner))
        except Exception:
            logger.warning("could not set the owner command menu yet (no chat with the owner)")

    public = await bot.get_my_commands(scope=BotCommandScopeDefault())
    logger.info("Public commands (%s): %s", len(public), " ".join(c.command for c in public))
    if owner:
        try:
            private = await bot.get_my_commands(scope=BotCommandScopeChat(chat_id=owner))
            logger.info("Owner commands (%s): %s", len(private), " ".join(c.command for c in private))
        except Exception:
            logger.info("owner menu not verifiable until the owner starts the bot")


async def post_init(application: Application) -> None:
    me = await application.bot.get_me()
    logger.info("MARWAN AI is up as @%s", me.username)
    application.create_task(_configure_bot(application))

    svc = application.bot_data["services"]
    owner = svc.config.owner_id
    if owner is None:
        logger.warning("OWNER_ID is empty: nobody can use the owner panel. Get your id with /whoami.")

    # Never run on a guessed model name: ask the key which models it actually has.
    configured = svc.settings.model()
    try:
        resolved, available = await svc.gemini.resolve_model(configured)
    except AIError as exc:
        logger.error("Could not list models on this key: %s", exc)
    else:
        logger.info("Key has %s models; using %s", len(available), resolved)
        if resolved != configured:
            logger.warning("Model %s is not on this key; switched to %s", configured, resolved)
            svc.settings.set_model(resolved)
            if owner:
                try:
                    await application.bot.send_message(
                        owner,
                        f"⚠️ الموديل {configured} مش موجود على المفتاح، البوت اشتغل بـ {resolved}. "
                        "تقدر تغيّره من /model.",
                    )
                except Exception:
                    logger.debug("could not tell the owner about the model switch", exc_info=True)


def main() -> int:
    try:
        config = load_config()
    except ConfigError as exc:
        print(f"\n❌ {exc}\n", file=sys.stderr)
        return 2

    setup_logging(config)
    logger.info("Starting MARWAN AI v%s", __version__)

    # Free hosting wipes the disk: bring the database back before opening it.
    store = GistStore(config.github_token, config.gist_id)
    if store.enabled:
        try:
            if asyncio.run(restore_on_boot(config.db_path, store)):
                logger.info("Database restored from the snapshot store")
        except Exception:
            logger.exception("restore on boot failed; starting with a fresh database")

    db = Database(config.db_path, config.timezone)
    gemini = GeminiService(
        api_key=config.gemini_api_key,
        default_model=config.default_model,
        fallback_model=config.fallback_model,
    )
    application = (
        Application.builder()
        .token(config.bot_token)
        .concurrent_updates(True)
        .post_init(post_init)
        .build()
    )
    async def backup_job(_job_context) -> None:
        path = await run_backup(db, config.data_dir / "backups", store)
        if path is not None:
            logger.info("Scheduled backup: %s", path.name)

    application.bot_data["services"] = build_services(config, db, gemini)
    application.bot_data["backup_job"] = backup_job
    application.bot_data["version"] = __version__
    register_all(application)

    if application.job_queue is not None:
        application.job_queue.run_repeating(
            backup_job, interval=config.backup_interval_minutes * 60, first=90
        )
    else:
        logger.warning("Job queue unavailable: scheduled backups are off")

    if config.port:
        start_health_server(config.port)

    try:
        for attempt in range(1, 4):
            try:
                application.run_polling(
                    allowed_updates=Update.ALL_TYPES, drop_pending_updates=True
                )
                break
            except Conflict:
                if attempt == 3:
                    raise
                logger.warning(
                    "Another instance is still polling (attempt %s/3); retrying in 15s", attempt
                )
                time.sleep(15)
    except InvalidToken:
        print(
            "\n❌ تليجرام رفض التوكن. راجع BOT_TOKEN في .env (هاته تاني من @BotFather).\n"
            "Telegram rejected the token: check BOT_TOKEN in .env.",
            file=sys.stderr,
        )
        return 1
    except KeyboardInterrupt:
        logger.info("Stopped by the user.")
    finally:
        db.close()
        logger.info("Stopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
