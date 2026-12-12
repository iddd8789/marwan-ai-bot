"""Telegram formatting helpers: Markdown-ish text to Telegram HTML, splitting, safe sends."""

from __future__ import annotations

import re
from typing import Any, Awaitable, Callable

from telegram.constants import ParseMode
from telegram.error import BadRequest

MAX_LEN = 3900

_FENCE_RE = re.compile(r"```([a-zA-Z0-9_+-]*)\n?(.*?)```", re.S)
_INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
_BOLD_RE = re.compile(r"\*\*([^*\n]+)\*\*")
_BOLD2_RE = re.compile(r"__([^_\n]+)__")
_ITALIC_RE = re.compile(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])")
_ITALIC2_RE = re.compile(r"(?<![\w_])_([^_\n]+)_(?![\w_])")
_STRIKE_RE = re.compile(r"~~([^~\n]+)~~")
_LINK_RE = re.compile(r"\[([^\]\n]+)\]\((https?://[^\s)]+)\)")
_HEADING_RE = re.compile(r"(?m)^#{1,6}\s*(.+)$")
_BULLET_RE = re.compile(r"(?m)^\s*[*-]\s+")
_TAG_RE = re.compile(r"</?(?:b|i|u|s|code|pre|a)(?:\s[^>]*)?>")
_ALLOWED_TAG_RE = re.compile(
    r"</?(?:b|i|u|s|code|pre)>|<a href=\"https?://[^\"\s]*\">|</a>"
)


def escape_html(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def strip_tags(html: str) -> str:
    return _TAG_RE.sub("", html)


def _balanced(html: str) -> bool:
    for tag in ("b", "i", "s", "code", "pre", "a"):
        if html.count(f"<{tag}>") != html.count(f"</{tag}>") or html.count(f"<{tag} ") != html.count(
            f"</{tag}>"
        ) - html.count(f"<{tag}>"):
            return False
    return True


def to_telegram_html(text: str) -> str:
    """Convert light Markdown and our own HTML tags into what Telegram accepts.

    Our texts already contain <b>/<code> tags; they are stashed before escaping so
    they survive, while any other angle brackets (including user text) are escaped.
    """
    raw = (text or "").replace("\r\n", "\n")
    stash: list[str] = []

    def keep(html: str) -> str:
        stash.append(html)
        return f"\x01{len(stash) - 1}\x02"

    raw = _ALLOWED_TAG_RE.sub(lambda m: keep(m.group(0)), raw)
    raw = _FENCE_RE.sub(
        lambda m: keep("<pre>" + escape_html(m.group(2).strip("\n")) + "</pre>"), raw
    )
    raw = _INLINE_CODE_RE.sub(lambda m: keep("<code>" + escape_html(m.group(1)) + "</code>"), raw)
    raw = escape_html(raw)

    raw = _BOLD_RE.sub(r"<b>\1</b>", raw)
    raw = _BOLD2_RE.sub(r"<b>\1</b>", raw)
    raw = _STRIKE_RE.sub(r"<s>\1</s>", raw)
    raw = _LINK_RE.sub(r'<a href="\2">\1</a>', raw)
    raw = _ITALIC_RE.sub(r"<i>\1</i>", raw)
    raw = _ITALIC2_RE.sub(r"<i>\1</i>", raw)
    raw = _HEADING_RE.sub(lambda m: "<b>" + m.group(1).strip() + "</b>", raw)
    raw = _BULLET_RE.sub("• ", raw)

    for index, html in enumerate(stash):
        raw = raw.replace(f"\x01{index}\x02", html)

    # `raw` is already escaped; dropping tags must not escape it a second time.
    return raw if _balanced(raw) else strip_tags(raw)


def split_text(text: str, limit: int = MAX_LEN) -> list[str]:
    """Split a long message on paragraph and line boundaries."""
    text = (text or "").strip()
    if not text:
        return []
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    current = ""
    for block in text.split("\n\n"):
        candidate = f"{current}\n\n{block}" if current else block
        if len(candidate) <= limit:
            current = candidate
            continue
        if current:
            chunks.append(current)
        if len(block) <= limit:
            current = block
            continue
        # A single huge block: cut it on line breaks, then hard.
        current = ""
        for line in block.split("\n"):
            candidate = f"{current}\n{line}" if current else line
            if len(candidate) <= limit:
                current = candidate
                continue
            if current:
                chunks.append(current)
            while len(line) > limit:
                chunks.append(line[:limit])
                line = line[limit:]
            current = line
    if current:
        chunks.append(current)
    return chunks


async def send_html(
    send: Callable[..., Awaitable[Any]],
    text: str,
    reply_markup: Any = None,
    **extra: Any,
) -> Any:
    """Send text as HTML, falling back to plain text when Telegram rejects the markup."""
    parts = split_text(text) or [""]
    message = None
    for index, part in enumerate(parts):
        markup = reply_markup if index == len(parts) - 1 else None
        html = to_telegram_html(part)
        try:
            message = await send(
                html,
                parse_mode=ParseMode.HTML,
                reply_markup=markup,
                disable_web_page_preview=True,
                **extra,
            )
        except BadRequest:
            message = await send(
                strip_tags(html) or part,
                reply_markup=markup,
                disable_web_page_preview=True,
                **extra,
            )
    return message


async def reply_html(update: Any, text: str, reply_markup: Any = None) -> Any:
    msg = update.effective_message
    if msg is None:
        return None
    return await send_html(msg.reply_text, text, reply_markup)


async def edit_html(update: Any, text: str, reply_markup: Any = None) -> Any:
    """Edit the message behind a callback, or send a new one if editing is impossible."""
    query = getattr(update, "callback_query", None)
    html = to_telegram_html(text)
    if query is not None and query.message is not None:
        try:
            return await query.edit_message_text(
                html,
                parse_mode=ParseMode.HTML,
                reply_markup=reply_markup,
                disable_web_page_preview=True,
            )
        except BadRequest:
            try:
                return await query.edit_message_text(
                    strip_tags(html), reply_markup=reply_markup, disable_web_page_preview=True
                )
            except BadRequest:
                pass
    return await reply_html(update, text, reply_markup)
