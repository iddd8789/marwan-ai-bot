"""User settings: persona, style, answer length, language, memory and data deletion."""

from __future__ import annotations

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..constants import LANGUAGES, LENGTHS, PERSONAS, STYLES
from ..keyboards import (
    confirm_menu,
    language_menu,
    length_menu,
    persona_menu,
    settings_menu,
    style_menu,
)
from ..texts import label, t
from ..ui import edit_html
from .guards import guarded, notice, services


def _arg(update: Update) -> str:
    query = getattr(update, "callback_query", None)
    data = getattr(query, "data", "") or ""
    return data.split(":")[-1]


def _name(options: dict, key: str, lang: str) -> str:
    item = options.get(key) or next(iter(options.values()))
    return f"{item['emoji']} {label(item, lang)}"


def _settings_text(user: dict, svc, lang: str) -> str:
    memory = t("memory_on" if user.get("memory_enabled") else "memory_off", lang)
    return t(
        "settings_title",
        lang,
        persona=_name(PERSONAS, str(user.get("persona")), lang),
        style=_name(STYLES, str(user.get("style")), lang),
        length=_name(LENGTHS, str(user.get("answer_length")), lang),
        language=_name(LANGUAGES, str(user.get("language")), lang),
        memory=memory,
        context=svc.settings.max_context_messages(),
        usage=svc.db.get_usage(int(user["user_id"])),
        limit=svc.settings.daily_limit(),
    )


@guarded()
async def show(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    await edit_html(update, _settings_text(user, svc, lang), settings_menu(user, lang))


@guarded()
async def show_persona(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    current = _name(PERSONAS, str(user.get("persona")), lang)
    await edit_html(update, t("persona_title", lang, current=current), persona_menu(str(user.get("persona")), lang))


@guarded()
async def set_persona(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    key = _arg(update)
    if key not in PERSONAS:
        await notice(update, t("error_generic", lang))
        return
    svc.users.update(int(user["user_id"]), persona=key)
    user["persona"] = key
    await edit_html(
        update,
        t("persona_set", lang, value=_name(PERSONAS, key, lang)),
        persona_menu(key, lang),
    )


@guarded()
async def show_style(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    current = _name(STYLES, str(user.get("style")), lang)
    await edit_html(update, t("style_title", lang, current=current), style_menu(str(user.get("style")), lang))


@guarded()
async def set_style(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    key = _arg(update)
    if key not in STYLES:
        await notice(update, t("error_generic", lang))
        return
    svc.users.update(int(user["user_id"]), style=key)
    user["style"] = key
    await edit_html(update, t("style_set", lang, value=_name(STYLES, key, lang)), style_menu(key, lang))


@guarded()
async def show_length(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    current = _name(LENGTHS, str(user.get("answer_length")), lang)
    await edit_html(
        update, t("length_title", lang, current=current), length_menu(str(user.get("answer_length")), lang)
    )


@guarded()
async def set_length(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    key = _arg(update)
    if key not in LENGTHS:
        await notice(update, t("error_generic", lang))
        return
    svc.users.update(int(user["user_id"]), answer_length=key)
    user["answer_length"] = key
    await edit_html(update, t("length_set", lang, value=_name(LENGTHS, key, lang)), length_menu(key, lang))


@guarded()
async def show_language(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    current = _name(LANGUAGES, lang, lang)
    await edit_html(update, t("language_title", lang, current=current), language_menu(lang, lang))


@guarded()
async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    key = _arg(update)
    if key not in LANGUAGES:
        await notice(update, t("error_generic", str(user.get("language") or "ar")))
        return
    svc.users.update(int(user["user_id"]), language=key)
    user["language"] = key
    await edit_html(
        update, t("language_set", key, value=_name(LANGUAGES, key, key)), settings_menu(user, key)
    )


@guarded()
async def toggle_memory(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    enabled = 0 if user.get("memory_enabled") else 1
    svc.users.update(int(user["user_id"]), memory_enabled=enabled)
    user["memory_enabled"] = enabled
    key = "memory_toggled_on" if enabled else "memory_toggled_off"
    await notice(update, t(key, lang))
    await edit_html(update, _settings_text(user, svc, lang), settings_menu(user, lang))


@guarded()
async def clear_context(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    svc.convs.new(int(user["user_id"]))
    await edit_html(update, t("settings_cleared", lang), settings_menu(user, lang))


@guarded()
async def ask_delete_data(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    await edit_html(update, t("settings_delete_all_confirm", lang), confirm_menu("deldata", lang))


@guarded()
async def delete_data(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    svc.db.delete_user_data(int(user["user_id"]))
    await edit_html(update, t("settings_delete_all_done", lang))


def register(app: Application) -> None:
    app.add_handler(CommandHandler("settings", show))
    app.add_handler(CommandHandler("persona", show_persona))
    app.add_handler(CommandHandler("language", show_language))
    app.add_handler(CommandHandler("lang", show_language))
