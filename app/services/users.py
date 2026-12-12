"""User records, ownership checks and the daily request limit."""

from __future__ import annotations

from ..config import Config
from ..db import Database
from .settings import Settings


class Users:
    def __init__(self, db: Database, config: Config, settings: Settings) -> None:
        self.db = db
        self.config = config
        self.settings = settings

    def register(self, tg_user: object) -> dict:
        row = self.db.upsert_user(
            user_id=int(getattr(tg_user, "id")),
            username=getattr(tg_user, "username", None),
            first_name=getattr(tg_user, "first_name", None),
            default_language=self.config.default_language,
        )
        return dict(row)

    def get(self, user_id: int) -> dict | None:
        row = self.db.get_user(user_id)
        return dict(row) if row is not None else None

    def update(self, user_id: int, **fields: object) -> None:
        self.db.update_user(user_id, **fields)

    def is_owner(self, user_id: int | None) -> bool:
        if user_id is None or self.config.owner_id is None:
            return False
        return int(user_id) == int(self.config.owner_id)

    def is_admin(self, user_id: int | None) -> bool:
        """The owner, or an assistant admin the owner added."""
        if user_id is None:
            return False
        if self.is_owner(user_id):
            return True
        return self.db.is_admin(int(user_id))

    def can_send_request(self, user_id: int) -> tuple[bool, int, int]:
        """Returns (allowed, used_today, limit). The owner is never limited."""
        limit = self.settings.daily_limit()
        used = self.db.get_usage(user_id)
        if self.is_owner(user_id) or limit <= 0:
            return True, used, limit
        return used < limit, used, limit

    def count_request(self, user_id: int) -> None:
        self.db.bump_usage(user_id)
        self.db.bump_ai_requests(user_id)
