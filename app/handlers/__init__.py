"""Registers every handler on the application."""

from __future__ import annotations

from telegram.ext import Application

from . import chat, common, errors, menu, owner, settings


def register_all(app: Application) -> None:
    common.register(app)
    settings.register(app)
    owner.register(app)
    chat.register(app)
    menu.register(app)  # the single callback router, added after the command handlers
    errors.register(app)
