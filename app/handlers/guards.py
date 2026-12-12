"""Shared gates: register the user, refuse blocked users, honour maintenance and features."""

from __future__ import annotations

import functools
import logging
from typing import Any, Callable, Coroutine

from telegram import Update
from telegram.ext import ContextTypes

from ..services import Services
from ..texts import t
from ..ui import reply_html

logger = logging.getLogger(__name__)


def services(context: ContextTypes.DEFAULT_TYPE) -> Services:
    return context.bot_data["services"]


async def notice(update: Update, text: str) -> None:
    """Show a message either as a popup (callback) or as a reply (message)."""
    query = getattr(update, "callback_query", None)
    if query is not None:
        try:
            await query.answer(text=text[:190], show_alert=True)
            return
        except Exception:  # pragma: no cover - Telegram edge cases
            logger.debug("callback answer failed", exc_info=True)
    await reply_html(update, text)


async def prepare(update: Update, context: ContextTypes.DEFAULT_TYPE) -> tuple[dict | None, bool]:
    """Register the user, then check blocked / maintenance. Returns (user, allowed)."""
    tg_user = update.effective_user
    if tg_user is None:
        return None, False
    svc = services(context)
    user = svc.users.register(tg_user)
    lang = str(user.get("language") or "ar")
    if user.get("is_blocked"):
        await notice(update, t("blocked", lang))
        return user, False
    if svc.settings.maintenance() and not svc.users.is_owner(tg_user.id):
        await notice(update, t("maintenance", lang))
        return user, False
    return user, True


def guarded(feature: str | None = None) -> Callable:
    """Wrap a handler that takes (update, context, user)."""

    def decorator(func: Callable[..., Coroutine[Any, Any, Any]]) -> Callable[..., Coroutine[Any, Any, Any]]:
        @functools.wraps(func)
        async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
            user, allowed = await prepare(update, context)
            if not allowed:
                return None
            svc = services(context)
            lang = str(user.get("language") or "ar")
            if feature and not svc.settings.feature_enabled(feature):
                await notice(update, t("feature_disabled", lang))
                return None
            context.user_data["user"] = user
            return await func(update, context, user)

        return wrapper

    return decorator


def admin_required(func: Callable[..., Coroutine[Any, Any, Any]]) -> Callable[..., Coroutine[Any, Any, Any]]:
    """Owner or an assistant admin: read-only parts of the panel."""

    @functools.wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user, allowed = await prepare(update, context)
        if not allowed:
            return None
        svc = services(context)
        lang = str(user.get("language") or "ar")
        if not svc.users.is_admin(update.effective_user.id):
            await notice(update, t("owner_only", lang))
            return None
        context.user_data["user"] = user
        return await func(update, context, user)

    return wrapper


def owner_only(func: Callable[..., Coroutine[Any, Any, Any]]) -> Callable[..., Coroutine[Any, Any, Any]]:
    @functools.wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user, allowed = await prepare(update, context)
        if not allowed:
            return None
        svc = services(context)
        lang = str(user.get("language") or "ar")
        if not svc.users.is_owner(update.effective_user.id):
            await notice(update, t("owner_only", lang))
            return None
        context.user_data["user"] = user
        return await func(update, context, user)

    return wrapper
