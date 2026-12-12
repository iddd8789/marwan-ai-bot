"""Saved answers."""

from __future__ import annotations

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..keyboards import favorite_item_menu, favorites_menu
from ..texts import t
from ..ui import edit_html
from .guards import guarded, services


def _arg(update: Update) -> str:
    query = getattr(update, "callback_query", None)
    data = getattr(query, "data", "") or ""
    return data.split(":")[-1]


@guarded("history")
async def show(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    favorites = svc.db.list_favorites(int(user["user_id"]), 10)
    if not favorites:
        await edit_html(update, t("fav_empty", lang), favorites_menu([], lang))
        return
    await edit_html(update, t("fav_title", lang), favorites_menu(favorites, lang))


@guarded("history")
async def open_item(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    raw = _arg(update)
    favorites = {int(row["id"]): row for row in svc.db.list_favorites(int(user["user_id"]), 50)}
    row = favorites.get(int(raw)) if raw.isdigit() else None
    if row is None:
        await show(update, context, user)
        return
    await edit_html(update, str(row["content"]), favorite_item_menu(int(row["id"]), lang))


@guarded("history")
async def delete(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    raw = _arg(update)
    if raw.isdigit():
        svc.db.delete_favorite(int(raw), int(user["user_id"]))
        await edit_html(update, t("fav_removed", lang))
    await show(update, context, user)


def register(app: Application) -> None:
    app.add_handler(CommandHandler("fav", show))
    app.add_handler(CommandHandler("favorites", show))
