"""Owner panel: stats, users, ban, model, features, logs, maintenance."""

from __future__ import annotations

import asyncio
import logging
import os
import sys
from pathlib import Path

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..ai.models import is_text_model
from ..constants import FEATURES, MODELS
from ..db import Database
from ..keyboards import (
    ai_panel_kb,
    broadcast_kb,
    broadcast_progress_kb,
    confirm_kb,
    features_menu,
    model_menu,
    owner_menu,
)
from ..services.stats import format_uptime
from ..texts import label, note, t
from ..ui import edit_html, reply_html
from .guards import admin_required, notice, owner_only, services

logger = logging.getLogger(__name__)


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


@admin_required
async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    await reply_html(update, _panel_text(svc, lang))


@admin_required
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


@admin_required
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


@admin_required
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


@admin_required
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
    app.add_handler(CommandHandler("broadcast", broadcast_start))
    app.add_handler(CommandHandler("backup", backup))
    app.add_handler(CommandHandler("restore", restore_start))
    app.add_handler(CommandHandler("restart", restart_ask))
    app.add_handler(CommandHandler("aisettings", ai_panel))
    app.add_handler(CommandHandler("admins", admins_list))
    app.add_handler(CommandHandler("addadmin", add_admin))
    app.add_handler(CommandHandler("removeadmin", remove_admin))
    app.add_handler(CommandHandler("adminlog", adminlog))
    app.add_handler(CommandHandler("helpadmin", help_admin))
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


# --------------------------------------------------------------------- broadcast
@owner_only
async def broadcast_start(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    context.user_data["pending"] = "broadcast"
    await reply_html(update, t("bc_prompt", lang), owner_menu(lang))


async def capture_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    """The owner's next message (text, photo, video, file) becomes the broadcast draft."""
    svc = services(context)
    lang = str(user.get("language") or "ar")
    context.user_data.pop("pending", None)
    if not svc.users.is_owner(int(user["user_id"])):
        return
    message = update.effective_message
    if message is None:
        return
    context.user_data["broadcast"] = {
        "chat_id": message.chat_id,
        "message_id": message.message_id,
    }
    recipients = [uid for uid in svc.db.list_user_ids() if uid != int(user["user_id"])]
    await reply_html(update, t("bc_preview", lang, count=len(recipients)), broadcast_kb(lang))


@owner_only
async def broadcast_send(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    draft = context.user_data.pop("broadcast", None)
    if not draft:
        await edit_html(update, t("bc_no_draft", lang), owner_menu(lang))
        return

    owner_id = int(user["user_id"])
    recipients = [uid for uid in svc.db.list_user_ids() if uid != owner_id]
    total = len(recipients)
    sent = failed = 0
    context.bot_data["bc_stop"] = False
    await edit_html(
        update, t("bc_sending", lang, done=0, total=total), broadcast_progress_kb(lang)
    )

    for index, uid in enumerate(recipients, start=1):
        if context.bot_data.get("bc_stop"):
            break
        try:
            await context.bot.copy_message(
                chat_id=uid,
                from_chat_id=draft["chat_id"],
                message_id=draft["message_id"],
            )
            sent += 1
        except Exception:
            failed += 1
        if index % 25 == 0:
            try:
                await edit_html(
                    update,
                    t("bc_sending", lang, done=index, total=total),
                    broadcast_progress_kb(lang),
                )
            except Exception:
                pass
        await asyncio.sleep(0.05)

    stopped = bool(context.bot_data.pop("bc_stop", False))
    svc.db.log_admin(owner_id, "broadcast", f"sent={sent} failed={failed} stopped={stopped}")
    key = "bc_stopped" if stopped else "bc_done"
    await edit_html(update, t(key, lang, sent=sent, failed=failed, total=total), owner_menu(lang))


@owner_only
async def broadcast_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    context.user_data.pop("broadcast", None)
    await edit_html(update, t("bc_cancelled", lang), owner_menu(lang))


@owner_only
async def broadcast_stop(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    context.bot_data["bc_stop"] = True
    await notice(update, t("bc_stopped", lang, sent="…", failed="…"))


# ----------------------------------------------------------------- backup/restore
@owner_only
async def backup(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    message = update.effective_message
    try:
        path = svc.db.backup_to(svc.config.data_dir / "backups")
        size = f"{path.stat().st_size / 1024:.0f} KB"
        svc.db.log_admin(int(user["user_id"]), "backup", path.name)
    except Exception as exc:
        await reply_html(update, t("backup_failed", lang, error=str(exc)[:120]))
        return
    if message is None:
        return
    try:
        await message.reply_document(
            document=str(path), filename=path.name, caption=t("backup_done", lang, size=size)
        )
    except Exception as exc:
        await reply_html(update, t("backup_failed", lang, error=str(exc)[:120]))


@owner_only
async def restore_start(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    context.user_data["pending"] = "restore"
    await reply_html(update, t("restore_prompt", lang))


async def capture_restore(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    """Validate the uploaded database, then ask before touching the live one."""
    svc = services(context)
    lang = str(user.get("language") or "ar")
    context.user_data.pop("pending", None)
    if not svc.users.is_owner(int(user["user_id"])):
        return
    message = update.effective_message
    document = getattr(message, "document", None)
    if document is None:
        context.user_data["pending"] = "restore"
        await reply_html(update, t("restore_invalid", lang))
        return
    try:
        telegram_file = await context.bot.get_file(document.file_id)
        data = await telegram_file.download_as_bytearray()
    except Exception as exc:
        await reply_html(update, t("restore_failed", lang, error=str(exc)[:120]))
        return

    temp_path = svc.config.data_dir / "restore-upload.db"
    temp_path.write_bytes(bytes(data))
    if not Database.is_valid_backup(temp_path):
        temp_path.unlink(missing_ok=True)
        context.user_data["pending"] = "restore"
        await reply_html(update, t("restore_invalid", lang))
        return

    users, chats = Database.count_in_backup(temp_path)
    context.user_data["confirm"] = {"action": "restore", "path": str(temp_path)}
    await reply_html(update, t("restore_confirm", lang, users=users, chats=chats), confirm_kb(lang))


async def _do_restore(
    update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict, path: str
) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    safety_name = "-"
    try:
        safety = svc.db.backup_to(svc.config.data_dir / "backups")
        safety_name = safety.name
        svc.db.restore_from(path)
    except Exception as exc:
        await edit_html(update, t("restore_failed", lang, error=str(exc)[:120]), owner_menu(lang))
        return
    finally:
        Path(path).unlink(missing_ok=True)
    svc.db.log_admin(int(user["user_id"]), "restore", safety_name)
    await edit_html(update, t("restore_done", lang, backup=safety_name), owner_menu(lang))


# ---------------------------------------------------------------------- restart
@owner_only
async def restart_ask(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    context.user_data["confirm"] = {"action": "restart"}
    await reply_html(update, t("restart_confirm", lang), confirm_kb(lang))


async def _do_restart(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    svc.db.log_admin(int(user["user_id"]), "restart", "")
    await edit_html(update, t("restarting", lang))
    logger.warning("Restart requested by the owner")
    await asyncio.sleep(1.2)
    try:
        os.execv(sys.executable, [sys.executable, *sys.argv])
    except OSError:
        logger.exception("Could not restart the process")


@owner_only
async def confirm_yes(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    payload = context.user_data.pop("confirm", None)
    if not payload:
        await notice(update, t("cancelled", lang))
        return
    action = payload.get("action")
    if action == "restart":
        await _do_restart(update, context, user)
    elif action == "restore":
        await _do_restore(update, context, user, str(payload.get("path", "")))
    else:
        await notice(update, t("cancelled", lang))


@owner_only
async def confirm_no(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    payload = context.user_data.pop("confirm", None)
    if payload and payload.get("path"):
        Path(str(payload["path"])).unlink(missing_ok=True)
    await edit_html(update, t("cancelled", lang), owner_menu(lang))


# ---------------------------------------------------------------- AI settings
def _ai_text(svc, lang: str) -> str:
    return t(
        "ai_panel",
        lang,
        temperature=f"{svc.settings.temperature():.1f}",
        context=svc.settings.max_context_messages(),
        limit=svc.settings.daily_limit(),
        model=svc.settings.model(),
    )


@owner_only
async def ai_panel(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    await edit_html(update, _ai_text(svc, lang), ai_panel_kb(lang))


@owner_only
async def ai_adjust(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    parts = (getattr(getattr(update, "callback_query", None), "data", "") or "").split(":")
    field = parts[2] if len(parts) > 2 else ""
    direction = parts[3] if len(parts) > 3 else ""

    if field == "test":
        ok, detail = await svc.gemini.health_check()
        await notice(update, t("ai_test_ok" if ok else "ai_test_fail", lang, detail=str(detail)[:150]))
        return
    if field == "reset":
        svc.settings.set("temperature", "0.8")
        svc.settings.set("max_context_messages", "20")
        svc.settings.set("daily_limit", "60")
        svc.db.log_admin(int(user["user_id"]), "ai_reset", "")
        await notice(update, t("ai_reset_done", lang))
        await edit_html(update, _ai_text(svc, lang), ai_panel_kb(lang))
        return

    step = 1 if direction == "+" else -1
    if field == "temperature":
        value = round(min(max(svc.settings.temperature() + 0.1 * step, 0.0), 2.0), 1)
        svc.settings.set("temperature", f"{value:.1f}")
    elif field == "context":
        value = min(max(svc.settings.max_context_messages() + 2 * step, 2), 60)
        svc.settings.set("max_context_messages", str(value))
    elif field == "limit":
        value = min(max(svc.settings.daily_limit() + 10 * step, 0), 1000)
        svc.settings.set("daily_limit", str(value))
    else:
        await notice(update, t("error_generic", lang))
        return
    svc.db.log_admin(int(user["user_id"]), "ai_setting", f"{field}={value}")
    await edit_html(update, _ai_text(svc, lang), ai_panel_kb(lang))


# -------------------------------------------------------------------- admins
@admin_required
async def admins_list(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    rows = svc.db.list_admins()
    if not rows:
        await reply_html(update, t("admins_empty", lang))
        return
    lines = [
        f"• <code>{row['user_id']}</code> — {row['level']} — {str(row['created_at'])[:10]}"
        for row in rows
    ]
    await reply_html(update, t("admins_title", lang, rows="\n".join(lines)))


@owner_only
async def add_admin(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    target = _user_id_from(update, context)
    if target is None:
        await reply_html(update, t("owner_not_found", lang))
        return
    if svc.users.is_owner(target):
        await reply_html(update, t("admin_is_owner", lang))
        return
    svc.db.add_admin(target, int(user["user_id"]))
    svc.db.log_admin(int(user["user_id"]), "add_admin", str(target))
    await reply_html(update, t("admin_added", lang, user_id=target))


@owner_only
async def remove_admin(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    target = _user_id_from(update, context)
    if target is None:
        await reply_html(update, t("owner_not_found", lang))
        return
    svc.db.remove_admin(target)
    svc.db.log_admin(int(user["user_id"]), "remove_admin", str(target))
    await reply_html(update, t("admin_removed", lang, user_id=target))


@admin_required
async def adminlog(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    rows = svc.db.recent_admin_logs(10)
    if not rows:
        await reply_html(update, t("adminlog_empty", lang))
        return
    lines = [
        f"• {str(row['created_at'])[:16].replace('T', ' ')} — <code>{row['admin_id']}</code> — "
        f"{row['action']} {row['details'] or ''}".strip()
        for row in rows
    ]
    await reply_html(update, t("adminlog_title", lang, rows="\n".join(lines)))


@admin_required
async def help_admin(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    lang = str(user.get("language") or "ar")
    await reply_html(update, t("helpadmin", lang))
