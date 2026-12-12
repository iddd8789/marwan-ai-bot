"""Picking a model that actually exists on the caller's key, never a guessed name."""

from __future__ import annotations

import re

# Names that look like chat models we do not want for a text assistant.
_EXCLUDED = (
    "image",
    "imagen",
    "nano-banana",
    "tts",
    "live",
    "transcribe",
    "embedding",
    "deep-research",
    "robotics",
    "lyria",
    "veo",
    "omni",
    "genie",
    "computer-use",
    "decision",
    "antigravity",
)

# Tried in order when the configured model is not on the key.
PREFERRED_ORDER = (
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
    "gemini-3.7-flash",
    "gemini-3.1-flash-lite",
    "gemini-4-hydrogen",  # on the key, but too slow to answer a chat message
    "gemini-2.5-flash",
)

_VERSION_RE = re.compile(r"gemini-(\d+(?:\.\d+)?)")


def normalize(name: str) -> str:
    """The API returns 'models/gemini-...'; everything else uses the bare name."""
    return (name or "").split("/")[-1].strip()


def is_text_model(name: str) -> bool:
    bare = normalize(name).lower()
    if not bare.startswith(("gemini-", "gemma-")):
        return False
    return not any(bad in bare for bad in _EXCLUDED)


def _version(name: str) -> float:
    match = _VERSION_RE.search(name)
    return float(match.group(1)) if match else 0.0


def rank(name: str) -> tuple[float, int, str]:
    """Higher version first, full models before lite, then alphabetical."""
    bare = normalize(name)
    return (_version(bare), 0 if "lite" not in bare else -1, bare)


def pick_model(available: list[str], preferred: str = "") -> str | None:
    """Return the model to use: the preferred one if the key has it, else the best available."""
    models = [normalize(name) for name in available]
    wanted = normalize(preferred)
    if wanted and wanted in models:
        return wanted
    for candidate in PREFERRED_ORDER:
        if candidate in models:
            return candidate
    text_models = [name for name in models if is_text_model(name)]
    if not text_models:
        return None
    text_models.sort(key=rank, reverse=True)
    return text_models[0]
