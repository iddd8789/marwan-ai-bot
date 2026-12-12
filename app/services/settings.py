"""Bot-wide settings kept in the database, with sane defaults."""

from __future__ import annotations

import json

from ..config import Config
from ..constants import DEFAULT_SETTINGS, FEATURES
from ..db import Database


class Settings:
    def __init__(self, db: Database, config: Config) -> None:
        self.db = db
        self.config = config

    # ------------------------------------------------------------- raw values
    def get(self, key: str) -> str:
        stored = self.db.get_setting(key, "")
        if stored != "":
            return stored
        return DEFAULT_SETTINGS.get(key, "")

    def get_int(self, key: str, default: int = 0) -> int:
        try:
            return int(float(self.get(key)))
        except (TypeError, ValueError):
            return default

    def get_float(self, key: str, default: float = 0.0) -> float:
        try:
            return float(self.get(key))
        except (TypeError, ValueError):
            return default

    def set(self, key: str, value: object) -> None:
        self.db.set_setting(key, str(value))

    # ----------------------------------------------------------------- values
    def model(self) -> str:
        return self.db.get_setting("model", "") or self.config.default_model

    def set_model(self, model: str) -> None:
        self.db.set_setting("model", model)

    def temperature(self) -> float:
        value = self.get_float("temperature", 0.8)
        return min(max(value, 0.0), 2.0)

    def max_context_messages(self) -> int:
        value = self.get_int("max_context_messages", 20)
        return min(max(value, 2), 60)

    def daily_limit(self) -> int:
        value = self.get_int("daily_limit", 60)
        return max(value, 0)

    def maintenance(self) -> bool:
        return self.get("maintenance") == "1"

    def set_maintenance(self, enabled: bool) -> None:
        self.set("maintenance", "1" if enabled else "0")

    def welcome_text(self) -> str:
        return self.db.get_setting("welcome_text", "")

    def support_link(self) -> str:
        return self.db.get_setting("support_link", "") or self.config.support_link

    # --------------------------------------------------------------- features
    def features(self) -> dict[str, bool]:
        defaults = {key: bool(item.get("default")) for key, item in FEATURES.items()}
        raw = self.db.get_setting("features", "")
        if not raw:
            return defaults
        try:
            stored = json.loads(raw)
        except (TypeError, ValueError):
            return defaults
        if not isinstance(stored, dict):
            return defaults
        for key in defaults:
            if key in stored:
                defaults[key] = bool(stored[key])
        return defaults

    def feature_enabled(self, key: str) -> bool:
        return bool(self.features().get(key, False))

    def set_feature(self, key: str, enabled: bool) -> None:
        features = self.features()
        features[key] = enabled
        self.db.set_setting("features", json.dumps(features))
