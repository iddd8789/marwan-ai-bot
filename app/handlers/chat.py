"""The core of the bot: text messages become Gemini answers with follow-up buttons."""

from __future__ import annotations

import asyncio
import logging
import time

from telegram import Update
from telegram.constants import ChatAction, ParseMode
from telegram.ext import Application, ContextTypes, MessageHandler, filters

from ..ai.gemini import AIError, AIKeyError, AIModelError, AIRateLimitError, AISafetyError
from ..ai.prompt import ACTION_PROMPTS, build_system_prompt, conversation_title, to_contents
from ..constants import LENGTHS
from ..keyboards import chat_actions
from ..texts import t
from ..ui import escape_html, reply_html
from .guards import guarded, services
from .history import search_history

logger = logging.getLogger(__name__)

MAX_FAVORITES = 50

ERROR_KEYS = (
    (AIKeyError, "error_key"),
    (AIRateLimitError, "error_rate_limit"),
    (AIModelError, "error_model"),
    (AISafetyError, "error_safety"),
)


async def _keep_typing(chat) -> None:
    try:
        while True:
            await chat.send_action(ChatAction.TYPING)
            await asyncio.sleep(4.5)
    except asyncio.CancelledError:
        raise
    except Exception:  # pragma: no cover - typing is cosmetic
        logger.debug("typing indicator stopped", exc_info=True)


def _alert_owner(context: ContextTypes.DEFAULT_TYPE, key: str, text: str) -> None:
    """Tell the owner once an hour about a broken key or model, so it is not missed."""
    svc = services(context)
    if not svc.config.owner_id:
        return
    seen = context.bot_data.setdefault("owner_alerts", {})
    now = time.time()
    if now - float(seen.get(key, 0)) < 3600:
        return
    seen[key] = now

    async def _send() -> None:
        try:
            await context.bot.send_message(svc.config.owner_id, text[:900])
        except Exception:
            logger.debug("owner alert failed", exc_info=True)

    asyncio.create_task(_send())


async def _report_ai_error(
    update: Update, context: ContextTypes.DEFAULT_TYPE, lang: str, exc: AIError
) -> None:
    key = "error_generic"
    for error_type, text_key in ERROR_KEYS:
        if isinstance(exc, error_type):
            key = text_key
            break
    logger.warning("Gemini error (%s): %s", type(exc).__name__, exc)
    await reply_html(update, t(key, lang))
    if key in {"error_key", "error_model"}:
        _alert_owner(context, key, f"⚠️ MARWAN AI: {key}\n{exc}")


async def answer(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    user: dict,
    conv: dict,
    extra_instruction: str | None = None,
) -> None:
    """Ask Gemini for the next reply in this conversation and show it."""
    svc = services(context)
    lang = str(user.get("language") or "ar")
    user_id = int(user["user_id"])

    allowed, _used, limit = svc.users.can_send_request(user_id)
    if not allowed:
        await reply_html(update, t("limit_reached", lang, limit=limit))
        return

    history = svc.convs.history(user, int(conv["id"]))
    if extra_instruction:
        history = history + [("user", extra_instruction)]
    contents = to_contents(history)
    if not contents:
        await reply_html(update, t("nothing_to_regenerate", lang))
        return

    model = svc.settings.model()
    system = build_system_prompt(user, svc.config.bot_name, model)
    length = LENGTHS.get(str(user.get("answer_length") or "medium"), LENGTHS["medium"])

    message = update.effective_message
    typing = asyncio.create_task(_keep_typing(message.chat)) if message is not None else None
    try:
        result = await svc.gemini.generate(
            contents=contents,
            system_instruction=system,
            max_output_tokens=int(length["max_tokens"]),
            temperature=svc.settings.temperature(),
            model=model,
        )
    except AIError as exc:
        await _report_ai_error(update, context, lang, exc)
        return
    except Exception as exc:  # never leave the user without an answer
        logger.exception("unexpected Gemini failure")
        svc.db.log_error(user_id, "chat.answer", repr(exc))
        await reply_html(update, t("error_generic", lang))
        return
    finally:
        if typing is not None:
            typing.cancel()

    svc.users.count_request(user_id)
    svc.convs.add_assistant(user_id, int(conv["id"]), result.text, result.model)

    text = result.text
    if result.truncated:
        text = f"{text}\n\n{t('error_too_long', lang)}"
    await reply_html(update, text, chat_actions(lang))


@guarded("chat")
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    message = update.effective_message
    text = (message.text or "").strip() if message is not None else ""
    if not text:
        return

    if context.user_data.pop("pending", None) == "search":
        await search_history(update, context, user, text)
        return

    svc = services(context)
    user_id = int(user["user_id"])
    conv = svc.convs.active(user_id)
    if not svc.db.get_messages(int(conv["id"]), 1):
        svc.db.rename_conversation(int(conv["id"]), conversation_title(text))
    svc.convs.add_user(user_id, int(conv["id"]), text)
    await answer(update, context, user, conv)


@guarded("chat")
async def regenerate(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    conv = svc.convs.active(int(user["user_id"]))
    if svc.convs.last_assistant(int(conv["id"])) is None:
        await reply_html(update, t("nothing_to_regenerate", lang))
        return
    svc.convs.drop_last_assistant(int(conv["id"]))
    await answer(update, context, user, conv)


@guarded("chat")
async def continue_answer(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    await _follow_up(update, context, user, "continue")


@guarded("chat")
async def shorten(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    await _follow_up(update, context, user, "shorten")


@guarded("chat")
async def explain(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    await _follow_up(update, context, user, "explain")


async def _follow_up(
    update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict, action: str
) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    conv = svc.convs.active(int(user["user_id"]))
    if svc.convs.last_assistant(int(conv["id"])) is None:
        await reply_html(update, t("nothing_to_regenerate", lang))
        return
    instruction = ACTION_PROMPTS[action].get(lang) or ACTION_PROMPTS[action]["ar"]
    await answer(update, context, user, conv, extra_instruction=instruction)


@guarded("chat")
async def copy_answer(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    message = update.effective_message
    conv = svc.convs.active(int(user["user_id"]))
    last = svc.convs.last_assistant(int(conv["id"]))
    if last is None or message is None:
        await reply_html(update, t("nothing_to_regenerate", lang))
        return
    await message.reply_text(
        f"{t('copy_hint', lang)}\n\n<pre>{escape_html(str(last['content']))}</pre>",
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


@guarded("chat")
async def share_answer(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    conv = svc.convs.active(int(user["user_id"]))
    last = svc.convs.last_assistant(int(conv["id"]))
    if last is None:
        await reply_html(update, t("nothing_to_regenerate", lang))
        return
    await reply_html(update, str(last["content"]))


@guarded("chat")
async def save_answer(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    svc = services(context)
    lang = str(user.get("language") or "ar")
    user_id = int(user["user_id"])
    conv = svc.convs.active(user_id)
    last = svc.convs.last_assistant(int(conv["id"]))
    if last is None:
        await reply_html(update, t("nothing_to_regenerate", lang))
        return
    if svc.db.count_favorites(user_id) >= MAX_FAVORITES:
        await reply_html(update, t("fav_full", lang, limit=MAX_FAVORITES))
        return
    svc.db.add_favorite(user_id, str(last["content"]), int(last["id"]))
    await reply_html(update, t("fav_added", lang))


@guarded()
async def not_text(update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict) -> None:
    """Photos, files and voice notes arrive in phase 2; count them for the stats now."""
    svc = services(context)
    lang = str(user.get("language") or "ar")
    message = update.effective_message
    if message is not None:
        if message.photo:
            svc.db.incr_counter("images_received")
        elif message.document or message.audio:
            svc.db.incr_counter("files_received")
    await reply_html(update, t("not_text", lang))


def register(app: Application) -> None:
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(
        MessageHandler(
            filters.PHOTO | filters.VOICE | filters.AUDIO | filters.Document.ALL | filters.VIDEO,
            not_text,
        )
    )
