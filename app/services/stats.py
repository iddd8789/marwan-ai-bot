"""Small helpers for the owner dashboard."""

from __future__ import annotations

import time


def format_uptime(started_at: float) -> str:
    seconds = int(max(time.time() - started_at, 0))
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes = rest // 60
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours or days:
        parts.append(f"{hours}h")
    parts.append(f"{minutes}m")
    return " ".join(parts)
