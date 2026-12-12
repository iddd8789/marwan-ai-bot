"""Business logic that sits between the handlers and the database."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from ..config import Config
from ..db import Database
from .conversation import Conversations
from .settings import Settings
from .users import Users


@dataclass
class Services:
    config: Config
    db: Database
    settings: Settings
    users: Users
    convs: Conversations
    gemini: Any
    started_at: float = field(default_factory=time.time)


def build_services(config: Config, db: Database, gemini: Any) -> Services:
    settings = Settings(db, config)
    return Services(
        config=config,
        db=db,
        settings=settings,
        users=Users(db, config, settings),
        convs=Conversations(db, settings),
        gemini=gemini,
        started_at=time.time(),
    )
