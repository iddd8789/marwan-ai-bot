"""Turn Telegram photos, documents and voice notes into Gemini parts."""

from __future__ import annotations

import html
import io
import re
import zipfile
from dataclasses import dataclass, field

from google.genai import types

from .prompt import MEDIA_INSTRUCTIONS

MAX_MEDIA_BYTES = 15 * 1024 * 1024  # Telegram bots can download 20MB; keep a margin
MAX_TEXT_CHARS = 120_000

DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PDF_TYPE = "application/pdf"
TEXT_TYPES = {
    "text/plain",
    "text/markdown",
    "text/csv",
    "text/html",
    "application/json",
    "application/xml",
    "text/x-python",
    "application/javascript",
    "text/javascript",
}


class MediaError(Exception):
    """Carries the text key the handler should show the user."""

    def __init__(self, key: str) -> None:
        super().__init__(key)
        self.key = key


@dataclass
class MediaPayload:
    parts: list[types.Part] = field(default_factory=list)
    description: str = ""


async def _download(bot, file_id: str) -> bytes:
    try:
        telegram_file = await bot.get_file(file_id)
        data = await telegram_file.download_as_bytearray()
    except Exception as exc:  # network, expired file, too big
        raise MediaError("media_failed") from exc
    if len(data) > MAX_MEDIA_BYTES:
        raise MediaError("file_too_large")
    if not data:
        raise MediaError("media_failed")
    return bytes(data)


def extract_docx_text(data: bytes) -> str:
    """Pull the readable text out of a .docx without extra dependencies."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            xml = archive.read("word/document.xml").decode("utf-8", "replace")
    except (KeyError, zipfile.BadZipFile, OSError) as exc:
        raise MediaError("unsupported_file") from exc
    xml = re.sub(r"</w:p>", "\n", xml)
    xml = re.sub(r"<w:tab[^>]*/>", "\t", xml)
    xml = re.sub(r"<[^>]+>", "", xml)
    text = html.unescape(xml)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not text:
        raise MediaError("unsupported_file")
    return text[:MAX_TEXT_CHARS]


def _instruction(kind: str, lang: str, caption: str) -> types.Part:
    base = MEDIA_INSTRUCTIONS[kind].get(lang) or MEDIA_INSTRUCTIONS[kind]["ar"]
    if caption:
        base = f"{base}\n\nكلام المستخدم مع المرفق: {caption}" if lang == "ar" else f"{base}\n\nUser caption: {caption}"
    return types.Part.from_text(text=base)


async def photo_payload(bot, message, lang: str) -> MediaPayload:
    photo = message.photo[-1] if message.photo else None
    if photo is None:
        raise MediaError("media_failed")
    data = await _download(bot, photo.file_id)
    caption = (message.caption or "").strip()
    parts = [
        types.Part.from_bytes(data=data, mime_type="image/jpeg"),
        _instruction("photo", lang, caption),
    ]
    return MediaPayload(parts=parts, description=caption or "[صورة]")


async def voice_payload(bot, message, lang: str) -> MediaPayload:
    media = message.voice or message.audio
    if media is None:
        raise MediaError("media_failed")
    data = await _download(bot, media.file_id)
    mime = getattr(media, "mime_type", None) or "audio/ogg"
    caption = (message.caption or "").strip()
    parts = [
        types.Part.from_bytes(data=data, mime_type=mime),
        _instruction("voice", lang, caption),
    ]
    return MediaPayload(parts=parts, description=caption or "[رسالة صوتية]")


async def document_payload(bot, message, lang: str) -> MediaPayload:
    document = message.document
    if document is None:
        raise MediaError("media_failed")
    data = await _download(bot, document.file_id)
    mime = (document.mime_type or "").lower()
    name = document.file_name or "file"
    caption = (message.caption or "").strip()
    label = f"[ملف: {name}]"

    if mime == PDF_TYPE or name.lower().endswith(".pdf"):
        parts = [
            types.Part.from_bytes(data=data, mime_type=PDF_TYPE),
            _instruction("file", lang, caption),
        ]
        return MediaPayload(parts=parts, description=f"{label} {caption}".strip())

    if mime == DOCX_TYPE or name.lower().endswith(".docx"):
        text = extract_docx_text(data)
        parts = [types.Part.from_text(text=f"{_instruction('file', lang, caption).text}\n\n--- {name} ---\n{text}")]
        return MediaPayload(parts=parts, description=f"{label} {caption}".strip())

    if mime in TEXT_TYPES or name.lower().endswith(
        (".txt", ".md", ".csv", ".json", ".py", ".js", ".html", ".css", ".xml", ".log")
    ):
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("utf-8", "replace")
        text = text[:MAX_TEXT_CHARS]
        if not text.strip():
            raise MediaError("unsupported_file")
        parts = [
            types.Part.from_text(
                text=f"{_instruction('file', lang, caption).text}\n\n--- {name} ---\n{text}"
            )
        ]
        return MediaPayload(parts=parts, description=f"{label} {caption}".strip())

    raise MediaError("unsupported_file")
