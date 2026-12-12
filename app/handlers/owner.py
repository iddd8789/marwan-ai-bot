"""Owner panel: stats, users, ban, model, features, logs, maintenance."""

from __future__ import annotations

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..ai.models import is_text_model
from ..constants import FEATURES, MODELS
from ..keyboards import features_menu, model_menu, owner_menu
from ..services.stats import format_uptime
from ..texts import label, note, t
from ..ui import edit_html, reply_html
from .guards import owner_only, services


def _arg(update: Update) -> str:
    query = getattr(update, "callback_query", None)
    data = getattr(query, "data", "") or ""
    parts = data.split(":")
    return parts[-1] if len(parts) > 2 else ""


def _panel_text(svc, lang: str) -> str:
    stats = svc.db.stats_summary()
    return t(
        "owner_home",
        lang,
        total_users=stats["total_users"],
        active_7d=stats["active_7d"],
        new_today=stats["new_today"],
        new_week=stats["new_week"],
        total_messages=stats["total_messages"],
        ai_requests=stats["ai_requests"],
        conversations=stats["conversations"],
        blocked=stats["blocked"],
        model=svc.settings.model(),
        maintenance=t("owner_on" if svc.settings.maintenance() else "owner_off", lang),
        uptime=format_uptime(svc.started_at),
    )


@owner_only
async def panel(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    await edit_html(update, _panel_text(svc, lang), owner_menu(lang))


@owner_only
async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    await reply_html(update, _panel_text(svc, lang))


@owner_only
async def users_list(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    rows = svc.db.list_users(15)
    if not rows:
        await reply_html(update, t("owner_not_found", lang))
        return
    lines = []
    for row in rows:
        block = "🚫" if row["is_blocked"] else "•"
        name = row["first_name"] or row["username"] or "-"
        lines.append(
            f"{block} <code>{row['user_id']}</code> {name} — "
            f"{row['messages_count']} msg — {str(row['last_seen_at'])[:10]}"
        )
    await reply_html(update, t("owner_users", lang, count=len(rows), rows="\n".join(lines)))


def _user_id_from(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int | None:
    args = getattr(context, "args", None) or []
    raw = (args[0] if args else "") or _arg(update)
    raw = (raw or "").strip()
    return int(raw) if raw.isdigit() else None


@owner_only
async def user_info(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    target = _user_id_from(update, context)
    row = svc.users.get(target) if target is not None else None
    if row is None:
        await reply_html(update, t("owner_not_found", lang))
        return
    await reply_html(
        update,
        t(
            "owner_user_info",
            lang,
            user_id=row["user_id"],
            name=row["first_name"] or "-",
            username=f"@{row['username']}" if row["username"] else "-",
            created=str(row["created_at"])[:16].replace("T", " "),
            last_seen=str(row["last_seen_at"])[:16].replace("T", " "),
            messages=row["messages_count"],
            requests=row["ai_requests"],
            persona=row["persona"],
            language=row["language"],
            blocked=t("owner_on" if row["is_blocked"] else "owner_off", lang),
        ),
    )


@owner_only
async def ban(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    target = _user_id_from(update, context)
    if target is None or svc.users.get(target) is None:
        await reply_html(update, t("owner_not_found", lang))
        return
    svc.db.block_user(target, "blocked by owner")
    svc.db.log_admin(int(user["user_id"]), "ban", str(target))
    await reply_html(update, t("owner_ban_ok", lang, user_id=target))


@owner_only
async def unban(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    target = _user_id_from(update, context)
    if target is None or svc.users.get(target) is None:
        await reply_html(update, t("owner_not_found", lang))
        return
    svc.db.unblock_user(target)
    svc.db.log_admin(int(user["user_id"]), "unban", str(target))
    await reply_html(update, t("owner_unban_ok", lang, user_id=target))


@owner_only
async def model_show(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    current = svc.settings.model()
    rows = "\n".join(f"• <code>{key}</code> — {note(item, lang)}" for key, item in MODELS.items())
    try:
        live = sorted(name for name in await svc.gemini.available_models() if is_text_model(name))
    except Exception:
        live = []
    if live:
        header = "المتاح على مفتاحك:" if lang == "ar" else "Available on your key:"
        rows += f"\n\n<b>{header}</b>\n" + "\n".join(f"• <code>{name}</code>" for name in live[:12])
    await edit_html(
        update, t("owner_model", lang, model=current, rows=rows), model_menu(current, lang)
    )


@owner_only
async def model_set(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    args = getattr(context, "args", None) or []
    name = (args[0] if args else "") or _arg(update)
    name = (name or "").strip()
    if name not in MODELS:
        await reply_html(update, t("owner_model_unknown", lang))
        return
    svc.settings.set_model(name)
    svc.db.log_admin(int(user["user_id"]), "set_model", name)
    await edit_html(update, t("owner_model_set", lang, model=name), owner_menu(lang))


@owner_only
async def features_show(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    features = svc.settings.features()
    rows = "\n".join(
        f"{'✅' if features.get(key) else '❌'} {item['emoji']} {label(item, lang)}"
        for key, item in FEATURES.items()
        if item.get("available")
    )
    await edit_html(update, t("owner_features", lang, rows=rows), features_menu(features, lang))


@owner_only
async def feature_toggle(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    key = _arg(update)
    item = FEATURES.get(key)
    if item is None or not item.get("available"):
        await reply_html(update, t("owner_feature_unknown", lang))
        return
    features = svc.settings.features()
    new_state = not features.get(key, False)
    svc.settings.set_feature(key, new_state)
    svc.db.log_admin(int(user["user_id"]), "toggle_feature", f"{key}={new_state}")
    await features_show(update, context)


@owner_only
async def toggle_maintenance(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    new_state = not svc.settings.maintenance()
    svc.settings.set_maintenance(new_state)
    svc.db.log_admin(int(user["user_id"]), "maintenance", str(new_state))
    await edit_html(
        update,
        t("owner_maintenance_on" if new_state else "owner_maintenance_off", lang),
        owner_menu(lang),
    )


@owner_only
async def maintenance_on(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    svc.settings.set_maintenance(True)
    await reply_html(update, t("owner_maintenance_on", lang))


@owner_only
async def maintenance_off(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    svc.settings.set_maintenance(False)
    await reply_html(update, t("owner_maintenance_off", lang))


@owner_only
async def logs(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    rows = svc.db.recent_errors(8)
    if not rows:
        await reply_html(update, t("owner_logs_empty", lang))
        return
    lines = [
        f"• {str(row['created_at'])[:16].replace('T', ' ')} | {row['where_from']} | "
        f"{' '.join(str(row['message']).split())[:140]}"
        for row in rows
    ]
    await reply_html(update, t("owner_logs", lang, rows="\n".join(lines)))


def register(app: Application) -> None:
    app.add_handler(CommandHandler("admin", panel))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("users", users_list))
    app.add_handler(CommandHandler("user", user_info))
    app.add_handler(CommandHandler("ban", ban))
    app.add_handler(CommandHandler("unban", unban))
    app.add_handler(CommandHandler("maintenance", maintenance_on))
    app.add_handler(CommandHandler("unmaintenance", maintenance_off))
    app.add_handler(CommandHandler("model", model_show))
    app.add_handler(CommandHandler("setmodel", model_set))
    app.add_handler(CommandHandler("features", features_show))
    app.add_handler(CommandHandler("logs", logs))
