"""One router for every inline button in the bot."""

from __future__ import annotations

from telegram import Update
from telegram.ext import Application, CallbackQueryHandler, ContextTypes

from ..constants import FEATURES, PAID_ONLY
from ..keyboards import main_menu
from ..texts import label, t
from ..ui import edit_html
from . import chat as chat_handlers
from . import favorites, history, owner, settings
from .guards import guarded, services

PATTERN = r"^(menu|persona|style|length|lang|mem|hist|fav|act|lock|hint|owner):"


def _arg(update: Update) -> str:
    query = getattr(update, "callback_query", None)
    data = getattr(query, "data", "") or ""
    return data.split(":")[-1]


@guarded()
async def show_main(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    await edit_html(
        update, t("menu_title", lang), main_menu(lang, svc.users.is_owner(int(user["user_id"])))
    )


@guarded()
async def show_help(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    await edit_html(update, t("help", lang), main_menu(lang))


@guarded()
async def show_about(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    await edit_html(
        update,
        t(
            "about",
            lang,
            bot_name=svc.config.bot_name,
            version=context.bot_data.get("version", "1.0.0"),
            model=svc.settings.model(),
        ),
        main_menu(lang),
    )


@guarded()
async def show_chat_hint(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    await edit_html(
        update, t("chat_hint", lang), main_menu(lang, svc.users.is_owner(int(user["user_id"])))
    )


@guarded()
async def hint(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    key = _arg(update)
    text_key = {"images": "media_hint_photo", "files": "media_hint_file", "voice": "media_hint_voice"}.get(
        key, "media_hint_photo"
    )
    await edit_html(update, t(text_key, lang), main_menu(lang, svc.users.is_owner(int(user["user_id"]))))


@guarded()
async def locked(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    key = _arg(update)
    if key in PAID_ONLY:
        item = PAID_ONLY[key]
        text = t(
            "locked_paid",
            lang,
            feature=label(item, lang),
            reason=str(item["reason_ar" if lang == "ar" else "reason_en"]),
        )
    elif key in FEATURES:
        text = t("locked_phase2", lang, feature=label(FEATURES[key], lang))
    else:
        text = t("error_generic", lang)
    await edit_html(update, text, main_menu(lang, svc.users.is_owner(int(user["user_id"]))))


async def _menu(update: Update, context: ContextTypes.DEFAULT_TYPE, action: str) -> None:
    if action in ("", "main", "back"):
        await show_main(update, context)
    elif action == "help":
        await show_help(update, context)
    elif action == "about":
        await show_about(update, context)
    elif action == "chat":
        await show_chat_hint(update, context)
    elif action == "settings":
        await settings.show(update, context)
    elif action == "persona":
        await settings.show_persona(update, context)
    elif action == "style":
        await settings.show_style(update, context)
    elif action == "length":
        await settings.show_length(update, context)
    elif action == "lang":
        await settings.show_language(update, context)
    elif action == "history":
        await history.show(update, context)
    elif action == "fav":
        await favorites.show(update, context)
    elif action == "clear":
        await settings.clear_context(update, context)
    elif action == "deldata":
        await settings.ask_delete_data(update, context)
    elif action == "deldata:yes":
        await settings.delete_data(update, context)
    elif action == "histdelall:yes":
        await history.delete_all(update, context)
    else:
        await show_main(update, context)


async def _hist(update: Update, context: ContextTypes.DEFAULT_TYPE, action: str) -> None:
    parts = action.split(":")
    kind = parts[0] if parts else ""
    if kind in ("", "page"):
        await history.show(update, context)
    elif kind == "open":
        await history.open_conversation(update, context)
    elif kind == "del":
        await history.delete(update, context)
    elif kind == "delall":
        if len(parts) > 1 and parts[1] == "yes":
            await history.delete_all(update, context)
        else:
            await history.ask_delete_all(update, context)
    elif kind == "search":
        await history.ask_search(update, context)
    elif kind == "new":
        await history.new_chat(update, context)
    else:
        await history.show(update, context)


async def _fav(update: Update, context: ContextTypes.DEFAULT_TYPE, action: str) -> None:
    if action == "show":
        await favorites.open_item(update, context)
    elif action == "del":
        await favorites.delete(update, context)
    else:
        await favorites.show(update, context)


async def _act(update: Update, context: ContextTypes.DEFAULT_TYPE, action: str) -> None:
    mapping = {
        "regen": chat_handlers.regenerate,
        "cont": chat_handlers.continue_answer,
        "short": chat_handlers.shorten,
        "explain": chat_handlers.explain,
        "copy": chat_handlers.copy_answer,
        "share": chat_handlers.share_answer,
        "fav": chat_handlers.save_answer,
    }
    handler = mapping.get(action)
    if handler is None:
        await show_main(update, context)
        return
    await handler(update, context)


async def _owner(update: Update, context: ContextTypes.DEFAULT_TYPE, action: str) -> None:
    parts = action.split(":")
    head = parts[0] if parts else ""
    if head in ("", "home"):
        await owner.panel(update, context)
    elif action == "yes":
        await owner.confirm_yes(update, context)
    elif action == "no":
        await owner.confirm_no(update, context)
    elif head == "bc":
        sub = parts[1] if len(parts) > 1 else ""
        if sub == "start":
            await owner.broadcast_start(update, context)
        elif sub == "send":
            await owner.broadcast_send(update, context)
        elif sub == "cancel":
            await owner.broadcast_cancel(update, context)
        elif sub == "stop":
            await owner.broadcast_stop(update, context)
        else:
            await owner.broadcast_start(update, context)
    elif action == "backup":
        await owner.backup(update, context)
    elif action == "restore":
        await owner.restore_start(update, context)
    elif action == "restart":
        await owner.restart_ask(update, context)
    elif action == "ai":
        await owner.ai_panel(update, context)
    elif head == "ai":
        await owner.ai_adjust(update, context)
    elif action == "admins":
        await owner.admins_list(update, context)
    elif action == "adminlog":
        await owner.adminlog(update, context)
    elif action == "stats":
        await owner.stats(update, context)
    elif action == "users":
        await owner.users_list(update, context)
    elif action == "model":
        await owner.model_show(update, context)
    elif action.startswith("model:"):
        await owner.model_set(update, context)
    elif action == "features":
        await owner.features_show(update, context)
    elif action.startswith("feat:"):
        await owner.feature_toggle(update, context)
    elif action == "logs":
        await owner.logs(update, context)
    elif action == "maintenance":
        await owner.toggle_maintenance(update, context)
    else:
        await owner.panel(update, context)


async def route(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    try:
        await query.answer()
    except Exception:  # the query can already be answered
        pass
    data = query.data or ""
    head, _, rest = data.partition(":")
    if head == "menu":
        await _menu(update, context, rest)
    elif head in ("persona", "style", "length", "lang"):
        handler = {
            "persona": settings.set_persona,
            "style": settings.set_style,
            "length": settings.set_length,
            "lang": settings.set_language,
        }[head]
        await handler(update, context)
    elif head == "mem":
        await settings.toggle_memory(update, context)
    elif head == "hist":
        await _hist(update, context, rest)
    elif head == "fav":
        await _fav(update, context, rest)
    elif head == "act":
        await _act(update, context, rest)
    elif head == "lock":
        await locked(update, context)
    elif head == "hint":
        await hint(update, context)
    elif head == "owner":
        await _owner(update, context, rest)
    else:
        await show_main(update, context)


def register(app: Application) -> None:
    app.add_handler(CallbackQueryHandler(route, pattern=PATTERN))
