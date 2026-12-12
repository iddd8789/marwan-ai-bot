"""Offline checks: database, prompts, keyboards, text formatting, handler wiring."""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

from google.genai import types
from telegram.ext import Application

from app.ai.gemini import AIResult, AISafetyError, GeminiService
from app.ai.models import is_text_model, normalize, pick_model
from app.ai.prompt import build_system_prompt, conversation_title, to_contents
from app.config import Config
from app.constants import FEATURES, LENGTHS, MODELS, PERSONAS, STYLES
from app.db import Database
from app.handlers import register_all
from app.handlers.menu import PATTERN
from app.keyboards import (
    ai_panel_kb,
    broadcast_kb,
    broadcast_progress_kb,
    confirm_kb,
    main_menu,
    features_menu,
    history_menu,
    language_menu,
    length_menu,
    model_menu,
    owner_menu,
    persona_menu,
    settings_menu,
    style_menu,
)
from app.services import build_services
from app.services.durability import (
    GistStore,
    decode_snapshot,
    encode_snapshot,
    prune_backups,
    restore_on_boot,
    run_backup,
)
from app.texts import TEXTS, t
from app.ui import split_text, strip_tags, to_telegram_html

ROOT = Path(__file__).resolve().parent.parent


def make_config(tmp: str) -> Config:
    return Config(
        bot_token="123456:TESTTOKEN",
        gemini_api_key="test-key-0123456789abcdef",
        owner_id=555,
        bot_name="MARWAN AI",
        default_model="gemini-4-hydrogen",
        fallback_model="gemini-3.5-flash-lite",
        db_path=Path(tmp) / "test.db",
        default_language="ar",
        timezone="Africa/Cairo",
        log_level="INFO",
        port=None,
        support_link="",
    )


class DatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "bot.db")
        self.config = make_config(self.tmp.name)
        self.svc = build_services(self.config, self.db, gemini=None)

    def tearDown(self) -> None:
        self.db.close()
        self.tmp.cleanup()

    def test_user_lifecycle(self) -> None:
        user = self.db.upsert_user(42, "marwan", "مروان")
        self.assertEqual(user["user_id"], 42)
        self.assertEqual(user["language"], "ar")
        self.assertEqual(user["persona"], "default")
        self.db.update_user(42, persona="programmer", answer_length="long")
        again = self.db.get_user(42)
        self.assertEqual(again["persona"], "programmer")
        self.assertEqual(again["answer_length"], "long")
        self.db.block_user(42, "spam")
        self.assertEqual(self.db.get_user(42)["is_blocked"], 1)
        self.db.unblock_user(42)
        self.assertEqual(self.db.get_user(42)["is_blocked"], 0)
        self.assertEqual(self.db.count_users(), 1)
        self.assertEqual(self.db.count_blocked(), 0)

    def test_conversations_and_messages(self) -> None:
        self.db.upsert_user(1, "a", "A")
        conv_id = self.db.create_conversation(1, "أول محادثة")
        self.db.add_message(1, conv_id, "user", "ازيك")
        self.db.add_message(1, conv_id, "assistant", "أهلاً بيك", "gemini-4-hydrogen")
        rows = self.db.get_messages(conv_id, 10)
        self.assertEqual([row["role"] for row in rows], ["user", "assistant"])
        self.assertEqual(self.db.get_last_message(conv_id, "assistant")["content"], "أهلاً بيك")
        self.assertEqual(self.db.count_messages(), 1)
        self.assertEqual(self.db.get_user(1)["messages_count"], 1)

        second = self.db.create_conversation(1, "تانية")
        active = self.db.get_active_conversation(1)
        self.assertEqual(active["id"], second)
        self.assertEqual(self.db.count_conversations(1), 2)

        found = self.db.search_messages(1, "ازيك")
        self.assertEqual(len(found), 1)
        self.assertEqual(self.db.search_messages(1, "غير موجود"), [])

        self.db.delete_conversation(conv_id, 1)
        self.assertIsNone(self.db.get_conversation(conv_id, 1))
        self.db.delete_all_conversations(1)
        self.assertEqual(self.db.count_conversations(1), 0)

    def test_favorites_usage_counters(self) -> None:
        self.db.upsert_user(7, None, "Seven")
        fav_id = self.db.add_favorite(7, "إجابة مهمة")
        self.assertEqual(self.db.count_favorites(7), 1)
        self.assertEqual(self.db.list_favorites(7)[0]["content"], "إجابة مهمة")
        self.db.delete_favorite(fav_id, 7)
        self.assertEqual(self.db.count_favorites(7), 0)

        self.assertEqual(self.db.bump_usage(7), 1)
        self.assertEqual(self.db.bump_usage(7), 2)
        self.assertEqual(self.db.get_usage(7), 2)

        self.db.bump_ai_requests(7)
        self.assertEqual(self.db.get_counter("ai_requests"), 1)

        self.db.log_admin(555, "ban", "7")
        self.db.log_error(7, "handler", "boom")
        self.assertEqual(len(self.db.recent_admin_logs()), 1)
        self.assertEqual(len(self.db.recent_errors()), 1)
        stats = self.db.stats_summary()
        self.assertEqual(stats["total_users"], 1)
        self.assertTrue(self.db.health_check())

    def test_services_settings(self) -> None:
        svc = self.svc
        self.assertEqual(svc.settings.model(), "gemini-4-hydrogen")
        svc.settings.set_model("gemini-3.5-flash-lite")
        self.assertEqual(svc.settings.model(), "gemini-3.5-flash-lite")
        self.assertTrue(svc.settings.feature_enabled("chat"))
        svc.settings.set_feature("images", False)
        self.assertFalse(svc.settings.feature_enabled("images"))
        svc.settings.set_feature("images", True)
        self.assertTrue(svc.settings.feature_enabled("images"))
        svc.settings.set_maintenance(True)
        self.assertTrue(svc.settings.maintenance())
        svc.settings.set_maintenance(False)
        self.assertFalse(svc.settings.maintenance())
        self.assertEqual(svc.settings.max_context_messages(), 20)
        self.assertEqual(svc.settings.daily_limit(), 60)

    def test_owner_and_limits(self) -> None:
        svc = self.svc
        svc.users.register(type("U", (), {"id": 555, "username": None, "first_name": "Owner"})())
        svc.users.register(type("U", (), {"id": 9, "username": "x", "first_name": "X"})())
        self.assertTrue(svc.users.is_owner(555))
        self.assertFalse(svc.users.is_owner(9))
        svc.settings.set("daily_limit", "2")
        for _ in range(2):
            allowed, _, _ = svc.users.can_send_request(9)
            self.assertTrue(allowed)
            svc.users.count_request(9)
        allowed, used, limit = svc.users.can_send_request(9)
        self.assertFalse(allowed)
        self.assertEqual((used, limit), (2, 2))
        self.assertTrue(svc.users.can_send_request(555)[0])

    def test_memory_toggle_shapes_context(self) -> None:
        svc = self.svc
        user = svc.users.register(type("U", (), {"id": 3, "username": None, "first_name": "N"})())
        conv = svc.convs.active(3)
        svc.convs.add_user(3, int(conv["id"]), "أول سؤال")
        svc.convs.add_assistant(3, int(conv["id"]), "أول رد")
        svc.convs.add_user(3, int(conv["id"]), "تاني سؤال")
        full = svc.convs.history(user, int(conv["id"]))
        self.assertEqual(len(full), 3)
        user["memory_enabled"] = 0
        short = svc.convs.history(user, int(conv["id"]))
        self.assertEqual(short, [("user", "تاني سؤال")])


class PromptTests(unittest.TestCase):
    def test_every_persona_builds(self) -> None:
        for lang in ("ar", "en"):
            for key in PERSONAS:
                user = {"language": lang, "persona": key, "style": "normal", "answer_length": "medium"}
                prompt = build_system_prompt(user, "MARWAN AI", "gemini-4-hydrogen")
                self.assertIn("MARWAN AI", prompt)
                self.assertGreater(len(prompt), 100)
                self.assertIn(PERSONAS[key]["prompt_ar" if lang == "ar" else "prompt_en"], prompt)
            for key in STYLES:
                user = {"language": lang, "persona": "default", "style": key, "answer_length": "short"}
                self.assertIn(STYLES[key]["prompt_ar" if lang == "ar" else "prompt_en"], build_system_prompt(user, "B", "m"))
            for key in LENGTHS:
                user = {"language": lang, "persona": "default", "style": "normal", "answer_length": key}
                self.assertIn(
                    LENGTHS[key]["instruction_ar" if lang == "ar" else "instruction_en"],
                    build_system_prompt(user, "B", "m"),
                )

    def test_to_contents_merges_and_starts_with_user(self) -> None:
        contents = to_contents([("assistant", "قديم"), ("user", "أ"), ("user", "ب"), ("assistant", "ج")])
        self.assertEqual(contents[0].role, "user")
        self.assertEqual(len(contents), 2)
        self.assertEqual(len(contents[0].parts), 2)
        self.assertEqual(contents[1].role, "model")
        self.assertEqual(to_contents([]), [])

    def test_titles(self) -> None:
        self.assertEqual(conversation_title("  سؤال   طويل  "), "سؤال طويل")
        self.assertEqual(len(conversation_title("ا" * 100)), 48)


class ModelTests(unittest.TestCase):
    def test_normalize(self) -> None:
        self.assertEqual(normalize("models/gemini-4-hydrogen"), "gemini-4-hydrogen")
        self.assertEqual(normalize("gemini-3.5-flash-lite"), "gemini-3.5-flash-lite")

    def test_configured_model_wins_when_present(self) -> None:
        available = ["models/gemini-4-hydrogen", "models/gemini-3.5-flash-lite"]
        self.assertEqual(pick_model(available, "gemini-3.5-flash-lite"), "gemini-3.5-flash-lite")

    def test_unknown_configured_model_falls_back(self) -> None:
        available = ["models/gemini-9-imaginary", "models/gemini-3.6-flash"]
        self.assertEqual(pick_model(available, "gemini-4-hydrogen"), "gemini-3.6-flash")

    def test_picks_newest_flash_when_nothing_known(self) -> None:
        available = ["models/gemini-2.0-flash-lite", "models/gemini-5.2-flash", "models/gemini-4-flash-lite"]
        self.assertEqual(pick_model(available, ""), "gemini-5.2-flash")

    def test_ignores_non_text_models(self) -> None:
        available = ["models/gemini-3.1-flash-image", "models/gemini-3.8-flash-tts", "models/gemini-3.5-flash"]
        self.assertEqual(pick_model(available, ""), "gemini-3.5-flash")
        self.assertFalse(is_text_model("gemini-nano-banana-3"))
        self.assertFalse(is_text_model("gemini-3.8-flash-tts"))
        self.assertFalse(is_text_model("text-embedding-004"))
        self.assertTrue(is_text_model("gemini-4-hydrogen"))

    def test_no_models_returns_none(self) -> None:
        self.assertIsNone(pick_model([], "gemini-4-hydrogen"))


class _FakePager:
    def __init__(self, items) -> None:
        self._items = list(items)

    def __aiter__(self):
        async def gen():
            for item in self._items:
                yield item

        return gen()


class _FakeModels:
    def __init__(self, models, response=None, error=None) -> None:
        self.models = models
        self.response = response
        self.error = error
        self.calls: list[dict] = []

    async def list(self):
        return _FakePager(self.models)

    async def generate_content(self, model, contents, config):
        self.calls.append({"model": model, "contents": contents, "config": config})
        if self.error is not None:
            raise self.error
        return self.response


class _FakeClient:
    def __init__(self, models) -> None:
        self.aio = type("Aio", (), {"models": models})()


def _model(name, actions=("generateContent",)):
    return type("M", (), {"name": name, "supported_actions": list(actions)})()


class GeminiServiceTests(unittest.TestCase):
    def service(self, models) -> GeminiService:
        return GeminiService(
            api_key="test",
            default_model="gemini-4-hydrogen",
            fallback_model="gemini-3.5-flash-lite",
            client=_FakeClient(models),
        )

    def test_available_models_filters_actions(self) -> None:
        models = _FakeModels(
            [
                _model("models/gemini-4-hydrogen"),
                _model("models/gemini-3.8-flash-tts", actions=["generateContent"]),
                _model("models/gemini-embedding-2", actions=["embedContent"]),
            ]
        )
        svc = self.service(models)
        available = self.run_async(svc.available_models())
        self.assertEqual(available, ["gemini-4-hydrogen", "gemini-3.8-flash-tts"])

    def test_resolve_model_uses_live_list(self) -> None:
        models = _FakeModels([_model("models/gemini-3.6-flash")])
        svc = self.service(models)
        chosen, available = self.run_async(svc.resolve_model("gemini-4-hydrogen"))
        self.assertEqual(chosen, "gemini-3.6-flash")
        self.assertIn("gemini-3.6-flash", available)

    def test_generate_returns_text(self) -> None:
        response = type(
            "R",
            (),
            {"text": "أهلاً بيك", "candidates": [type("C", (), {"finish_reason": "STOP"})()]},
        )()
        models = _FakeModels([_model("models/gemini-4-hydrogen")], response=response)
        svc = self.service(models)
        result = self.run_async(
            svc.generate(
                contents=[types.Content(role="user", parts=[types.Part.from_text(text="هاي")])],
                system_instruction="رد",
            )
        )
        self.assertIsInstance(result, AIResult)
        self.assertEqual(result.text, "أهلاً بيك")
        self.assertFalse(result.truncated)
        self.assertEqual(models.calls[0]["model"], "gemini-4-hydrogen")

    def test_generate_flags_truncation(self) -> None:
        response = type(
            "R",
            (),
            {"text": "نص طويل", "candidates": [type("C", (), {"finish_reason": "MAX_TOKENS"})()]},
        )()
        svc = self.service(_FakeModels([_model("models/gemini-4-hydrogen")], response=response))
        result = self.run_async(
            svc.generate(
                contents=[types.Content(role="user", parts=[types.Part.from_text(text="x")])],
                system_instruction="رد",
            )
        )
        self.assertTrue(result.truncated)

    def test_generate_reports_blocked_prompts(self) -> None:
        response = type(
            "R",
            (),
            {"text": "", "prompt_feedback": type("F", (), {"block_reason": "SAFETY"})(), "candidates": []},
        )()
        svc = self.service(_FakeModels([_model("models/gemini-4-hydrogen")], response=response))
        with self.assertRaises(AISafetyError):
            self.run_async(
                svc.generate(
                    contents=[types.Content(role="user", parts=[types.Part.from_text(text="x")])],
                    system_instruction="رد",
                )
            )

    def run_async(self, coro):
        import asyncio

        return asyncio.run(coro)


class KeyboardTests(unittest.TestCase):
    def all_keyboards(self) -> list:
        convs = [{"id": 1, "title": "محادثة"}]
        favs = [{"id": 1, "content": "نص"}]
        user = {"memory_enabled": 1, "persona": "default"}
        return [
            persona_menu("default"),
            style_menu("normal"),
            length_menu("medium"),
            language_menu("ar"),
            settings_menu(user),
            history_menu(convs, "ar", 0, True),
            owner_menu("ar"),
            model_menu("gemini-4-hydrogen"),
            features_menu({"chat": True, "images": False}),
            main_menu("ar"),
            main_menu("ar", True),
            confirm_kb("ar"),
            broadcast_kb("ar"),
            broadcast_progress_kb("ar"),
            ai_panel_kb("ar"),
            owner_menu("en"),
        ]

    def test_callback_data_is_routable(self) -> None:
        for markup in self.all_keyboards():
            for row in markup.inline_keyboard:
                for button in row:
                    data = button.callback_data or ""
                    self.assertLessEqual(len(data.encode()), 64, data)
                    self.assertRegex(data, PATTERN)

    def test_settings_and_owner_menus_keep_their_buttons(self) -> None:
        settings_flat = [
            b.callback_data for row in settings_menu({"memory_enabled": 1}).inline_keyboard for b in row
        ]
        self.assertIn("mem:toggle", settings_flat)
        owner_flat = [b.callback_data for row in owner_menu("ar").inline_keyboard for b in row]
        self.assertIn("owner:stats", owner_flat)


class TextTests(unittest.TestCase):
    def test_html_conversion(self) -> None:
        out = to_telegram_html("**عريض** و`كود` و<script>")
        self.assertIn("<b>عريض</b>", out)
        self.assertIn("<code>كود</code>", out)
        self.assertIn("&lt;script&gt;", out)
        self.assertNotIn("<script>", out)

    def test_code_fence(self) -> None:
        out = to_telegram_html("```python\nprint('a < b')\n```")
        self.assertIn("<pre>", out)
        self.assertIn("&lt;", out)

    def test_our_own_html_tags_survive(self) -> None:
        out = to_telegram_html("<b>أهلاً Marwan في MARWAN AI</b>\n<code>123</code>")
        self.assertIn("<b>أهلاً Marwan في MARWAN AI</b>", out)
        self.assertIn("<code>123</code>", out)
        self.assertNotIn("&lt;b&gt;", out)

    def test_user_angle_brackets_are_escaped(self) -> None:
        out = to_telegram_html("شوف <script>alert(1)</script> و <b>خبيث")
        self.assertIn("&lt;script&gt;", out)
        self.assertNotIn("<script>", out)
        self.assertNotIn("<b>خبيث", out)

    def test_unbalanced_markup_falls_back(self) -> None:
        out = to_telegram_html("**نص مفتوح")
        self.assertNotIn("<b>", out)

    def test_split(self) -> None:
        text = "\n\n".join(["فقرة " * 40] * 30)
        parts = split_text(text, 500)
        self.assertGreater(len(parts), 1)
        for part in parts:
            self.assertLessEqual(len(part), 500)
        self.assertEqual("".join(parts).count("فقرة"), text.count("فقرة"))

    def test_strip_tags(self) -> None:
        self.assertEqual(strip_tags("<b>x</b> <i>y</i>"), "x y")

    def test_all_used_keys_exist(self) -> None:
        pattern = re.compile(r'\bt\(\s*"([a-z0-9_]+)"')
        used: set[str] = set()
        for path in (ROOT / "app").rglob("*.py"):
            used.update(pattern.findall(path.read_text(encoding="utf-8")))
        for key in sorted(used):
            self.assertIn(key, TEXTS["ar"], f"missing Arabic text: {key}")
            self.assertIn(key, TEXTS["en"], f"missing English text: {key}")

    def test_texts_format_cleanly(self) -> None:
        for key, template in TEXTS["ar"].items():
            self.assertIsInstance(t(key, "ar"), str)
            self.assertIn(key, TEXTS["en"])
            placeholders = re.findall(r"{(\w+)}", template)
            self.assertEqual(set(placeholders), set(re.findall(r"{(\w+)}", TEXTS["en"][key])), key)


class WiringTests(unittest.TestCase):
    def test_application_registers_handlers(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        config = make_config(tmp.name)
        db = Database(Path(tmp.name) / "w.db")
        self.addCleanup(db.close)
        app = Application.builder().token("123456:TESTTOKEN").build()
        app.bot_data["services"] = build_services(config, db, gemini=None)
        app.bot_data["version"] = "1.0.0"
        register_all(app)
        handlers = app.handlers[0]
        self.assertGreaterEqual(len(handlers), 20)
        self.assertTrue(any(getattr(h, "callback", None) is not None for h in handlers))

    def test_models_are_free_text_models(self) -> None:
        for model in MODELS:
            self.assertTrue(model.startswith("gemini-"))
            self.assertNotIn("image", model)
        self.assertTrue(all(FEATURES[key]["available"] for key in ("chat", "history", "memory")))


if __name__ == "__main__":
    unittest.main()


class DurabilityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_prune_keeps_the_newest(self) -> None:
        import os

        for index in range(7):
            path = self.dir / f"bot-2026010{index}-000000.db"
            path.write_bytes(b"x")
            os.utime(path, (1_000_000 + index, 1_000_000 + index))
        removed = prune_backups(self.dir, keep=5)
        self.assertEqual(len(removed), 2)
        self.assertEqual(len(list(self.dir.glob("bot-*.db"))), 5)

    def test_snapshot_roundtrip(self) -> None:
        payload = encode_snapshot(b"database bytes here")
        self.assertEqual(decode_snapshot(payload), b"database bytes here")

    def test_upload_refuses_a_public_gist(self) -> None:
        client = _FakeHttpClient({"public": True})
        store = GistStore("token", "gist123", client=client)
        path = self.dir / "bot-1.db"
        path.write_bytes(b"data")
        self.assertFalse(self.run_async(store.upload(path)))
        self.assertFalse(client.patched)

    def test_upload_writes_to_a_secret_gist(self) -> None:
        client = _FakeHttpClient({"public": False})
        store = GistStore("token", "gist123", client=client)
        path = self.dir / "bot-1.db"
        path.write_bytes(b"data")
        self.assertTrue(self.run_async(store.upload(path)))
        self.assertTrue(client.patched)

    def test_restore_on_boot(self) -> None:
        source = Database(self.dir / "source.db")
        source.upsert_user(1234, "x", "X")
        source.close()
        payload = encode_snapshot((self.dir / "source.db").read_bytes())
        client = _FakeHttpClient(
            {"public": False, "files": {"marwan-ai-bot.db.gz.b64": {"content": payload}}}
        )
        store = GistStore("token", "gist123", client=client)
        target = self.dir / "fresh" / "bot.db"
        self.assertTrue(self.run_async(restore_on_boot(target, store)))
        restored = Database(target)
        self.assertIsNotNone(restored.get_user(1234))
        restored.close()

    def test_run_backup_writes_a_file(self) -> None:
        db = Database(self.dir / "bot.db")
        db.upsert_user(1, "a", "A")
        path = self.run_async(run_backup(db, self.dir / "backups"))
        self.assertIsNotNone(path)
        self.assertTrue(path.exists())
        self.assertTrue(Database.is_valid_backup(path))
        db.close()

    def run_async(self, coro):
        import asyncio

        return asyncio.run(coro)


class _FakeHttpResponse:
    def __init__(self, status: int = 200, payload: dict | None = None) -> None:
        self.status_code = status
        self._payload = payload or {}
        self.text = ""

    def json(self) -> dict:
        return self._payload


class _FakeHttpClient:
    def __init__(self, get_payload: dict, patch_status: int = 200) -> None:
        self.get_payload = get_payload
        self.patch_status = patch_status
        self.patched = False

    async def get(self, url, headers=None):
        return _FakeHttpResponse(200, self.get_payload)

    async def patch(self, url, headers=None, json=None):
        self.patched = True
        return _FakeHttpResponse(self.patch_status, {})
