"""Commands that every user can run: start, menu, help, about, cancel, whoami."""

from __future__ import annotations

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..keyboards import main_menu
from ..texts import t
from ..ui import reply_html
from .guards import guarded, prepare, services


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    svc = services(context)
    tg_user = update.effective_user
    if tg_user is None:
        return
    existing = svc.users.get(tg_user.id)
    user, allowed = await prepare(update, context)
    if not allowed:
        return
    lang = str(user.get("language") or "ar")
    name = tg_user.first_name or ("صاحبي" if lang == "ar" else "there")
    custom = svc.settings.welcome_text()
    if custom:
        text = custom.format(name=name, bot_name=svc.config.bot_name)
    else:
        key = "welcome" if existing is None else "welcome_back"
        text = t(key, lang, name=name, bot_name=svc.config.bot_name)
    await reply_html(update, text, main_menu(lang, svc.users.is_owner(tg_user.id)))


@guarded()
async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    svc = services(context)
    await reply_html(update, t("menu_title", lang), main_menu(lang, svc.users.is_owner(user["user_id"])))


@guarded()
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    await reply_html(update, t("help", lang), main_menu(lang))


@guarded()
async def about(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    await reply_html(
        update,
        t(
            "about",
            lang,
            bot_name=svc.config.bot_name,
            version=context.bot_data.get("version", "1.0.0"),
            model=svc.settings.model(),
        ),
    )


@guarded()
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    context.user_data.pop("pending", None)
    await reply_html(update, t("cancel_done", lang))


@guarded()
async def whoami(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    await reply_html(update, t("whoami", lang, user_id=update.effective_user.id))


def register(app: Application) -> None:
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", menu))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("about", about))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CommandHandler("whoami", whoami))
