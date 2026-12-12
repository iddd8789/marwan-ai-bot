"""Chat history: list, open, delete, search and start a new chat."""

from __future__ import annotations

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..constants import HISTORY_PAGE_SIZE
from ..keyboards import confirm_menu, conversation_menu, history_menu
from ..texts import t
from ..ui import edit_html
from .guards import guarded, services


def _arg(update: Update) -> str:
    query = getattr(update, "callback_query", None)
    data = getattr(query, "data", "") or ""
    parts = data.split(":")
    return parts[-1] if len(parts) > 2 else ""


def _preview(db, conv_id: int) -> str:
    rows = db.get_messages(conv_id, 6)
    if not rows:
        return ""
    lines = []
    for row in rows:
        who = "🧑" if row["role"] == "user" else "🤖"
        body = " ".join(str(row["content"]).split())[:300]
        lines.append(f"{who} {body}")
    return "\n\n".join(lines)


@guarded("history")
async def show(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    user_id = int(user["user_id"])
    query = getattr(update, "callback_query", None)
    data = getattr(query, "data", "") or ""
    raw = data.split(":")[-1] if data.startswith("hist:page:") else "0"
    page = int(raw) if raw.isdigit() else 0
    offset = page * HISTORY_PAGE_SIZE
    convs = svc.db.list_conversations(user_id, HISTORY_PAGE_SIZE, offset)
    if not convs:
        await edit_html(update, t("history_empty", lang), history_menu([], lang))
        return
    total = svc.db.count_conversations(user_id)
    await edit_html(
        update,
        t("history_title", lang),
        history_menu(convs, lang, page, has_more=total > offset + HISTORY_PAGE_SIZE),
    )


@guarded("history")
async def open_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    conv_id = _arg(update)
    if not conv_id.isdigit():
        await show(update, context, user)
        return
    conv = svc.db.get_conversation(int(conv_id), int(user["user_id"]))
    if conv is None:
        await show(update, context, user)
        return
    preview = _preview(svc.db, int(conv_id)) or t("history_preview_empty", lang)
    text = t(
        "history_open_title",
        lang,
        title=str(conv["title"]),
        date=str(conv["updated_at"])[:16].replace("T", " "),
        preview=preview,
    )
    await edit_html(update, text, conversation_menu(int(conv_id), lang))


@guarded("history")
async def delete(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    conv_id = _arg(update)
    if conv_id.isdigit():
        svc.db.delete_conversation(int(conv_id), int(user["user_id"]))
        await edit_html(update, t("history_deleted", lang))
    await show(update, context, user)


@guarded("history")
async def ask_delete_all(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    await edit_html(update, t("history_delete_all_confirm", lang), confirm_menu("histdelall", lang))


@guarded("history")
async def delete_all(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    svc.db.delete_all_conversations(int(user["user_id"]))
    await edit_html(update, t("history_delete_all_done", lang), history_menu([], lang))


@guarded("history")
async def ask_search(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    context.user_data["pending"] = "search"
    await edit_html(update, t("history_search_prompt", lang))


async def search_history(
    update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict, query: str
) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    query = (query or "").strip()
    if not query:
        await ask_search(update, context, user)
        return
    rows = svc.db.search_messages(int(user["user_id"]), query, 8)
    if not rows:
        await edit_html(update, t("history_search_empty", lang), history_menu([], lang))
        return
    lines = [t("history_search_results", lang, query=query), ""]
    for row in rows:
        who = "🧑" if row["role"] == "user" else "🤖"
        body = " ".join(str(row["content"]).split())[:220]
        lines.append(f"{who} <b>{row['conv_title']}</b>\n{body}\n")
    await edit_html(update, "\n".join(lines), history_menu([], lang))


@guarded("history")
async def new_chat(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    svc.convs.new(int(user["user_id"]))
    await edit_html(update, t("history_new_created", lang))


def register(app: Application) -> None:
    app.add_handler(CommandHandler("history", show))
    app.add_handler(CommandHandler("new", new_chat))
