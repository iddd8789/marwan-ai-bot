"""Check the bot token and the Gemini key before starting the bot.

    python check_setup.py           # token + model list + one real message
    python check_setup.py --full    # also a real image and a real file
"""

from __future__ import annotations

import argparse
import asyncio
import struct
import sys
import zlib

from google.genai import types
from telegram import Bot

from app.ai.gemini import AIError, GeminiService
from app.ai.models import is_text_model
from app.config import ConfigError, load_config


def make_png(width: int = 96, height: int = 96, rgb: tuple[int, int, int] = (0, 150, 70)) -> bytes:
    """A solid colour PNG built with the standard library only."""
    raw = b"".join(b"\x00" + bytes(rgb) * width for _ in range(height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def make_pdf(text: str) -> bytes:
    """A minimal but valid one page PDF, again with no extra dependencies."""
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
    ]
    stream = f"BT /F1 16 Tf 20 100 Td ({text}) Tj ET".encode()
    objects.append(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{index} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref_at = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_at}\n%%EOF\n"
    ).encode()
    return bytes(out)


async def ask(gemini: GeminiService, model: str, parts: list[types.Part], system: str = "") -> str:
    result = await gemini.generate(
        contents=[types.Content(role="user", parts=parts)],
        system_instruction=system or "رد بالعربي وباختصار.",
        max_output_tokens=512,
        model=model,
    )
    return result.text


async def run(full: bool) -> int:
    try:
        config = load_config()
    except ConfigError as exc:
        print(f"❌ {exc}")
        return 2

    print("1) توكن البوت ...")
    bot = Bot(config.bot_token)
    try:
        me = await bot.get_me()
        print(f"   ✅ @{me.username} ({me.first_name})")
    except Exception as exc:  # noqa: BLE001 - show exactly what Telegram said
        print(f"   ❌ تليجرام رفض التوكن: {exc}")
        return 1

    gemini = GeminiService(
        api_key=config.gemini_api_key,
        default_model=config.default_model,
        fallback_model=config.fallback_model,
    )

    print("2) موديلات المفتاح (ListModels) ...")
    try:
        available = await gemini.available_models()
    except AIError as exc:
        print(f"   ❌ مش عارف أقرا الموديلات: {exc}")
        return 1
    text_models = sorted(name for name in available if is_text_model(name))
    if not text_models:
        print("   ❌ المفتاح مش فيه أي موديل نصي متاح.")
        return 1
    print(f"   ✅ المفتاح شايف {len(available)} موديل، منهم {len(text_models)} نصي:")
    for name in text_models[:12]:
        print(f"      • {name}")

    chosen, _ = await gemini.resolve_model(config.default_model)
    if chosen == config.default_model:
        print(f"   ✅ الموديل المضبوط موجود: {chosen}")
    else:
        print(f"   ⚠️ الموديل المضبوط ({config.default_model}) مش على المفتاح، هستخدم: {chosen}")

    print("3) رسالة نصية حقيقية ...")
    try:
        answer = await ask(gemini, chosen, [types.Part.from_text(text="قول: تمام، أنا شغال")])
        print(f"   ✅ رد: {answer[:120]}")
    except AIError as exc:
        print(f"   ❌ فشل: {exc}")
        return 1

    if full:
        print("4) صورة حقيقية ...")
        try:
            answer = await ask(
                gemini,
                chosen,
                [
                    types.Part.from_bytes(data=make_png(), mime_type="image/png"),
                    types.Part.from_text(text="إيه اللون الأساسي في الصورة؟ كلمة واحدة."),
                ],
            )
            print(f"   ✅ رد على الصورة: {answer[:120]}")
        except AIError as exc:
            print(f"   ⚠️ الصورة فشلت: {exc}")

        print("5) ملف PDF حقيقي ...")
        try:
            answer = await ask(
                gemini,
                chosen,
                [
                    types.Part.from_bytes(
                        data=make_pdf("MARWAN AI TEST 4242"), mime_type="application/pdf"
                    ),
                    types.Part.from_text(text="إيه الرقم المكتوب في الملف؟"),
                ],
            )
            print(f"   ✅ رد على الـ PDF: {answer[:120]}")
        except AIError as exc:
            print(f"   ⚠️ الـ PDF فشل: {exc}")

        print("6) ملف نصي حقيقي ...")
        try:
            answer = await ask(
                gemini,
                chosen,
                [
                    types.Part.from_text(
                        text="--- report.txt ---\nالمبيعات زادت 20% في ديسمبر."
                    ),
                    types.Part.from_text(text="لخص الملف في سطر."),
                ],
            )
            print(f"   ✅ رد على الملف النصي: {answer[:120]}")
        except AIError as exc:
            print(f"   ⚠️ الملف النصي فشل: {exc}")

    print(f"7) OWNER_ID: {config.owner_id or 'مش متحدد (ابعت /whoami للبوت وحطه في .env)'}")
    print(f"8) قاعدة البيانات: {config.db_path}")
    print("\n✅ جاهز. شغّل البوت بـ: python run.py")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="MARWAN AI setup check")
    parser.add_argument("--full", action="store_true", help="also test an image and files")
    args = parser.parse_args()
    return asyncio.run(run(args.full))


if __name__ == "__main__":
    raise SystemExit(main())
