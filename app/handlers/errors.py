"""Last line of defence: log the failure, keep the bot alive, tell the user something sane."""

from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import Application, ContextTypes

from ..texts import t
from ..ui import reply_html
from .guards import services

logger = logging.getLogger(__name__)

IGNORED = ("Message is not modified", "Message to edit not found", "query is too old")


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    error = context.error
    text = str(error)
    if any(fragment in text for fragment in IGNORED):
        logger.debug("ignored Telegram error: %s", text)
        return

    logger.error("Unhandled error: %s", error, exc_info=error)
    try:
        svc = services(context)
        user = getattr(update, "effective_user", None)
        svc.db.log_error(getattr(user, "id", None), "handler", repr(error))
    except Exception:
        logger.debug("could not log the error to the database", exc_info=True)

    if isinstance(update, Update) and update.effective_message is not None:
        try:
            await reply_html(update, t("error_generic", "ar"))
        except Exception:
            logger.debug("could not tell the user about the error", exc_info=True)


def register(app: Application) -> None:
    app.add_error_handler(error_handler)
