"""Check the token and the Gemini key before starting the bot.

    python check_setup.py
"""

from __future__ import annotations

import asyncio
import sys

from telegram import Bot

from app.ai.gemini import GeminiService
from app.config import ConfigError, load_config


async def run() -> int:
    try:
        config = load_config()
    except ConfigError as exc:
        print(f"❌ {exc}")
        return 2

    print("1) بنجرب توكن البوت ...")
    bot = Bot(config.bot_token)
    try:
        me = await bot.get_me()
        print(f"   ✅ التوكن شغال: @{me.username} ({me.first_name})")
    except Exception as exc:  # noqa: BLE001 - show whatever Telegram said
        print(f"   ❌ التوكن مش شغال: {exc}")
        return 1

    print("2) بنجرب مفتاح Gemini ...")
    gemini = GeminiService(
        api_key=config.gemini_api_key,
        default_model=config.default_model,
        fallback_model=config.fallback_model,
    )
    ok, detail = await gemini.health_check()
    if ok:
        print(f"   ✅ جيميناي بيرد: {detail}")
    else:
        print(f"   ❌ جيميناي مش شغال: {detail}")
        return 1

    print(f"3) OWNER_ID: {config.owner_id or 'مش متحدد (استخدم /whoami وحطه في .env)'}")
    print(f"4) قاعدة البيانات: {config.db_path}")
    print("\n✅ كل حاجة جاهزة. شغل البوت بـ: python run.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(run()))
