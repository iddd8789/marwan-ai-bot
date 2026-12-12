"""Chat sessions: the active conversation, stored messages and the context window."""

from __future__ import annotations

from ..db import Database
from .settings import Settings


class Conversations:
    def __init__(self, db: Database, settings: Settings) -> None:
        self.db = db
        self.settings = settings

    def active(self, user_id: int) -> dict:
        conv = self.db.get_active_conversation(user_id)
        if conv is None:
            conv_id = self.db.create_conversation(user_id, "محادثة جديدة")
            conv = self.db.get_conversation(conv_id)
        return dict(conv)

    def new(self, user_id: int, title: str = "محادثة جديدة") -> dict:
        conv_id = self.db.create_conversation(user_id, title)
        return dict(self.db.get_conversation(conv_id))

    def add_user(self, user_id: int, conv_id: int, text: str) -> int:
        return self.db.add_message(user_id, conv_id, "user", text)

    def add_assistant(self, user_id: int, conv_id: int, text: str, model: str | None = None) -> int:
        return self.db.add_message(user_id, conv_id, "assistant", text, model)

    def history(self, user: dict, conv_id: int) -> list[tuple[str, str]]:
        """The messages to send to Gemini, honouring the memory toggle and context size."""
        limit = 1 if not user.get("memory_enabled") else self.settings.max_context_messages()
        rows = self.db.get_messages(conv_id, limit)
        return [(str(row["role"]), str(row["content"])) for row in rows]

    def last_assistant(self, conv_id: int) -> dict | None:
        row = self.db.get_last_message(conv_id, "assistant")
        return dict(row) if row is not None else None

    def last_user(self, conv_id: int) -> dict | None:
        row = self.db.get_last_message(conv_id, "user")
        return dict(row) if row is not None else None

    def drop_last_assistant(self, conv_id: int) -> None:
        row = self.db.get_last_message(conv_id, "assistant")
        if row is not None:
            self.db.soft_delete_message(int(row["id"]))
