"""End-to-end simulation of the handlers with fake Telegram objects and a fake Gemini."""

from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path

from app.ai.gemini import AIKeyError, AIResult
from app.config import Config
from app.db import Database
from app.handlers import chat, common, favorites, history, menu, owner, settings
from app.services import build_services


class FakeChat:
    def __init__(self) -> None:
        self.actions: list[str] = []

    async def send_action(self, action, **kwargs):
        self.actions.append(str(action))


class FakeFile:
    def __init__(self, data: bytes) -> None:
        self._data = data

    async def download_as_bytearray(self) -> bytearray:
        return bytearray(self._data)


class FakeMessage:
    def __init__(
        self,
        text: str = "",
        chat: FakeChat | None = None,
        photo=None,
        document=None,
        voice=None,
        audio=None,
        caption: str = "",
    ) -> None:
        self.message_id = 11
        self.chat_id = 100
        self.documents_sent: list[dict] = []
        self.text = text
        self.chat = chat or FakeChat()
        self.photo = photo
        self.document = document
        self.voice = voice
        self.audio = audio
        self.caption = caption
        self.replies: list[tuple[str, dict]] = []

    async def reply_text(self, text: str, **kwargs):
        self.replies.append((text, kwargs))
        return FakeMessage(text=text, chat=self.chat)

    async def reply_document(self, **kwargs):
        self.documents_sent.append(kwargs)
        return FakeMessage(chat=self.chat)


class FakeUser:
    def __init__(self, user_id: int, first_name: str = "Tester", username: str | None = None) -> None:
        self.id = user_id
        self.first_name = first_name
        self.username = username
        self.is_bot = False


class FakeQuery:
    def __init__(self, data: str, message: FakeMessage) -> None:
        self.data = data
        self.message = message
        self.answers: list[str | None] = []
        self.edited: tuple[str, dict] | None = None

    async def answer(self, text: str | None = None, show_alert: bool = False) -> None:
        self.answers.append(text)

    async def edit_message_text(self, text: str, **kwargs):
        self.edited = (text, kwargs)
        return FakeMessage(text=text)


class FakeUpdate:
    def __init__(self, user: FakeUser, message: FakeMessage | None = None, query: FakeQuery | None = None):
        self.effective_user = user
        self.callback_query = query
        self.effective_message = message or (query.message if query else None)


FILES = {
    "photo-1": b"\xff\xd8\xff\xe0 fake jpeg bytes",
    "pdf-1": b"%PDF-1.4 fake pdf bytes",
    "txt-1": "تقرير بسيط: المبيعات زادت 20%".encode("utf-8"),
    "voice-1": b"OggS fake opus bytes",
    "zip-1": b"PK\x03\x04 fake zip bytes",
}


class FakeBot:
    def __init__(self, files: dict | None = None) -> None:
        self.messages: list[tuple[int, str]] = []
        self.copied: list[tuple[int, int]] = []
        self.files = files or {}

    async def copy_message(self, chat_id, from_chat_id, message_id, **kwargs):
        self.copied.append((int(chat_id), int(message_id)))

    async def get_file(self, file_id):
        if file_id not in self.files:
            raise RuntimeError("file not found")
        return FakeFile(self.files[file_id])

    async def send_message(self, chat_id, text, **kwargs):
        self.messages.append((int(chat_id), text))
        return FakeMessage(text=text)


class FakeContext:
    def __init__(self, services) -> None:
        self.bot_data = {"services": services, "version": "1.0.0"}
        self.user_data: dict = {}
        self.args: list[str] = []
        self.bot = FakeBot(FILES)
        self.error: BaseException | None = None


class FakeGemini:
    def __init__(self, text: str = "أهلاً، ده رد تجريبي", error: BaseException | None = None) -> None:
        self.text = text
        self.error = error
        self.calls: list[dict] = []

    async def generate(self, contents, system_instruction, max_output_tokens=4096, temperature=None, model=None):
        self.calls.append(
            {
                "contents": contents,
                "system": system_instruction,
                "max_tokens": max_output_tokens,
                "model": model,
            }
        )
        if self.error is not None:
            raise self.error
        return AIResult(self.text, model or "fake", False)


def make_config(tmp: str, owner_id: int | None = 555) -> Config:
    return Config(
        bot_token="123456:TESTTOKEN",
        gemini_api_key="test-key-0123456789abcdef",
        owner_id=owner_id,
        bot_name="MARWAN AI",
        default_model="gemini-4-hydrogen",
        fallback_model="gemini-3.5-flash-lite",
        db_path=Path(tmp) / "flow.db",
        default_language="ar",
        timezone="Africa/Cairo",
        log_level="INFO",
        port=None,
        support_link="",
    )


class FlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.config = make_config(self.tmp.name)
        self.db = Database(Path(self.tmp.name) / "flow.db")
        self.gemini = FakeGemini()
        self.svc = build_services(self.config, self.db, self.gemini)
        self.context = FakeContext(self.svc)
        self.user = FakeUser(555, "مروان", "marwan")
        self.other = FakeUser(777, "زائر")
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)

    def tearDown(self) -> None:
        self.loop.close()
        self.db.close()
        self.tmp.cleanup()

    def run_async(self, coro):
        return self.loop.run_until_complete(coro)

    # ------------------------------------------------------------------ tests
    def test_start_creates_user_and_menu(self) -> None:
        message = FakeMessage("/start")
        update = FakeUpdate(self.user, message)
        self.run_async(common.start(update, self.context))
        self.assertTrue(message.replies)
        text, kwargs = message.replies[-1]
        self.assertIn("MARWAN AI", text)
        self.assertIsNotNone(kwargs.get("reply_markup"))
        self.assertIsNotNone(self.svc.users.get(555))

    def test_text_message_gets_answer_and_is_stored(self) -> None:
        message = FakeMessage("اشرحلي الجاذبية")
        update = FakeUpdate(self.other, message)
        self.run_async(chat.handle_text(update, self.context))

        self.assertEqual(len(self.gemini.calls), 1)
        self.assertEqual(message.replies[-1][0], "أهلاً، ده رد تجريبي")
        self.assertIsNotNone(message.replies[-1][1].get("reply_markup"))

        conv = self.svc.db.get_active_conversation(777)
        rows = self.svc.db.get_messages(int(conv["id"]), 10)
        self.assertEqual([row["role"] for row in rows], ["user", "assistant"])
        self.assertEqual(conv["title"], "اشرحلي الجاذبية")
        self.assertEqual(self.svc.db.get_usage(777), 1)

    def test_second_message_sends_context(self) -> None:
        self.run_async(chat.handle_text(FakeUpdate(self.other, FakeMessage("أول سؤال")), self.context))
        self.run_async(chat.handle_text(FakeUpdate(self.other, FakeMessage("تاني سؤال")), self.context))
        contents = self.gemini.calls[-1]["contents"]
        self.assertEqual(len(contents), 3)
        self.assertEqual(contents[0].role, "user")
        self.assertEqual(contents[-1].role, "user")

    def test_persona_reaches_the_system_prompt(self) -> None:
        query = FakeQuery("persona:set:programmer", FakeMessage())
        self.run_async(menu.route(FakeUpdate(self.other, query=query), self.context))
        self.assertEqual(self.svc.users.get(777)["persona"], "programmer")
        self.run_async(chat.handle_text(FakeUpdate(self.other, FakeMessage("اكتب كود")), self.context))
        self.assertIn("مبرمج خبير", self.gemini.calls[-1]["system"])

    def test_regenerate_replaces_last_answer(self) -> None:
        self.run_async(chat.handle_text(FakeUpdate(self.other, FakeMessage("سؤال")), self.context))
        query = FakeQuery("act:regen", FakeMessage())
        self.run_async(menu.route(FakeUpdate(self.other, query=query), self.context))
        conv = self.svc.db.get_active_conversation(777)
        live = [row for row in self.svc.db.get_messages(int(conv["id"]), 10) if row["role"] == "assistant"]
        self.assertEqual(len(live), 1)
        self.assertEqual(len(self.gemini.calls), 2)

    def test_continue_adds_instruction_without_storing_it(self) -> None:
        self.run_async(chat.handle_text(FakeUpdate(self.other, FakeMessage("احكي قصة")), self.context))
        self.run_async(menu.route(FakeUpdate(self.other, query=FakeQuery("act:cont", FakeMessage())), self.context))
        last_contents = self.gemini.calls[-1]["contents"]
        self.assertEqual(last_contents[-1].role, "user")
        conv = self.svc.db.get_active_conversation(777)
        users = [row for row in self.svc.db.get_messages(int(conv["id"]), 20) if row["role"] == "user"]
        self.assertEqual(len(users), 1)

    def test_daily_limit_stops_requests(self) -> None:
        self.svc.settings.set("daily_limit", "1")
        self.run_async(chat.handle_text(FakeUpdate(self.other, FakeMessage("واحد")), self.context))
        message = FakeMessage("اتنين")
        self.run_async(chat.handle_text(FakeUpdate(self.other, message), self.context))
        self.assertEqual(len(self.gemini.calls), 1)
        self.assertIn("حد", message.replies[-1][0] + " " + str(message.replies[-1][1]))

    def test_blocked_user_is_refused(self) -> None:
        self.svc.users.register(self.other)
        self.db.block_user(777, "test")
        message = FakeMessage("مرحبا")
        self.run_async(chat.handle_text(FakeUpdate(self.other, message), self.context))
        self.assertEqual(len(self.gemini.calls), 0)
        self.assertIn("محظور", message.replies[-1][0])

    def test_maintenance_blocks_users_but_not_owner(self) -> None:
        self.svc.settings.set_maintenance(True)
        blocked = FakeMessage("مرحبا")
        self.run_async(chat.handle_text(FakeUpdate(self.other, blocked), self.context))
        self.assertIn("الصيانة", blocked.replies[-1][0])
        self.run_async(chat.handle_text(FakeUpdate(self.user, FakeMessage("مرحبا")), self.context))
        self.assertEqual(len(self.gemini.calls), 1)

    def test_owner_panel_is_guarded(self) -> None:
        intruder = FakeMessage("/admin")
        self.run_async(owner.panel(FakeUpdate(self.other, intruder), self.context))
        self.assertIn("للمالك", intruder.replies[-1][0])

        boss = FakeMessage("/admin")
        self.run_async(owner.panel(FakeUpdate(self.user, boss), self.context))
        self.assertIn("لوحة التحكم", boss.replies[-1][0])

    def test_owner_ban_command(self) -> None:
        self.svc.users.register(self.other)
        self.context.args = ["777"]
        self.run_async(owner.ban(FakeUpdate(self.user, FakeMessage("/ban 777")), self.context))
        self.assertEqual(self.db.get_user(777)["is_blocked"], 1)
        self.run_async(owner.unban(FakeUpdate(self.user, FakeMessage("/unban 777")), self.context))
        self.assertEqual(self.db.get_user(777)["is_blocked"], 0)

    def test_locked_buttons_explain_the_free_tier(self) -> None:
        query = FakeQuery("lock:google_search", FakeMessage())
        self.run_async(menu.route(FakeUpdate(self.other, query=query), self.context))
        text = query.edited[0]
        self.assertIn("جوجل", text)
        self.assertIn("المفتاح المجاني", text)

    def test_history_and_favorites(self) -> None:
        self.run_async(chat.handle_text(FakeUpdate(self.other, FakeMessage("سؤال مهم")), self.context))
        self.run_async(menu.route(FakeUpdate(self.other, query=FakeQuery("menu:history", FakeMessage())), self.context))
        self.run_async(
            FakeUpdate(self.other, query=FakeQuery("hist:open:1", FakeMessage()))
        ) if False else None
        conv = self.svc.db.get_active_conversation(777)
        query = FakeQuery(f"hist:open:{conv['id']}", FakeMessage())
        self.run_async(menu.route(FakeUpdate(self.other, query=query), self.context))
        self.assertIn("سؤال مهم", query.edited[0])

        self.run_async(menu.route(FakeUpdate(self.other, query=FakeQuery("act:fav", FakeMessage())), self.context))
        self.assertEqual(self.db.count_favorites(777), 1)
        query = FakeQuery("menu:fav", FakeMessage())
        self.run_async(menu.route(FakeUpdate(self.other, query=query), self.context))
        self.assertIn("المفضلة", query.edited[0])

    def test_new_chat_resets_context(self) -> None:
        self.run_async(chat.handle_text(FakeUpdate(self.other, FakeMessage("قديم")), self.context))
        self.run_async(menu.route(FakeUpdate(self.other, query=FakeQuery("hist:new", FakeMessage())), self.context))
        self.run_async(chat.handle_text(FakeUpdate(self.other, FakeMessage("جديد")), self.context))
        self.assertEqual(len(self.gemini.calls[-1]["contents"]), 1)

    def test_search_flow(self) -> None:
        self.run_async(chat.handle_text(FakeUpdate(self.other, FakeMessage("الفيزياء سهلة")), self.context))
        self.run_async(menu.route(FakeUpdate(self.other, query=FakeQuery("hist:search", FakeMessage())), self.context))
        self.assertEqual(self.context.user_data.get("pending"), "search")
        query = FakeQuery("", FakeMessage())
        message = FakeMessage("الفيزياء")
        update = FakeUpdate(self.other, message)
        self.run_async(chat.handle_text(update, self.context))
        self.assertNotIn("pending", self.context.user_data)

    def test_ai_key_error_is_explained(self) -> None:
        self.gemini.error = AIKeyError("API key not valid")
        message = FakeMessage("سؤال")
        self.run_async(chat.handle_text(FakeUpdate(self.other, message), self.context))
        self.assertIn("المفتاح", message.replies[-1][0])
        self.assertEqual(self.svc.db.get_usage(777), 0)

    def test_settings_and_memory_toggle(self) -> None:
        self.run_async(chat.handle_text(FakeUpdate(self.other, FakeMessage("واحد")), self.context))
        self.run_async(menu.route(FakeUpdate(self.other, query=FakeQuery("mem:toggle", FakeMessage())), self.context))
        self.assertEqual(self.svc.users.get(777)["memory_enabled"], 0)
        self.run_async(chat.handle_text(FakeUpdate(self.other, FakeMessage("اتنين")), self.context))
        self.assertEqual(len(self.gemini.calls[-1]["contents"]), 1)

    def test_owner_toggles_features(self) -> None:
        query = FakeQuery("owner:feat:chat", FakeMessage())
        self.run_async(menu.route(FakeUpdate(self.user, query=query), self.context))
        self.assertFalse(self.svc.settings.feature_enabled("chat"))
        message = FakeMessage("مرحبا")
        self.run_async(chat.handle_text(FakeUpdate(self.other, message), self.context))
        self.assertIn("مقفولة", message.replies[-1][0])

    def test_every_callback_runs_without_error(self) -> None:
        """Every button in the bot is routed through its handler at least once."""
        self.run_async(chat.handle_text(FakeUpdate(self.user, FakeMessage("سؤال للاختبار")), self.context))
        callbacks = [
            "menu:main", "menu:chat", "menu:help", "menu:about", "menu:settings",
            "menu:persona", "persona:set:friend", "menu:style", "style:set:formal",
            "menu:length", "length:set:short", "menu:lang", "lang:set:ar",
            "menu:history", "hist:new", "hist:search", "menu:fav", "fav:show:1",
            "act:regen", "act:cont", "act:short", "act:explain", "act:copy",
            "act:share", "act:fav", "fav:del:1",
            "lock:images", "lock:files", "lock:voice", "lock:image_gen", "lock:google_search",
            "owner:home", "owner:stats", "owner:users", "owner:model",
            "owner:model:gemini-3.8-flash", "owner:features", "owner:feat:translate",
            "owner:logs", "owner:maintenance", "owner:maintenance",
            "mem:toggle", "mem:toggle", "menu:clear",
        ]
        for data in callbacks:
            query = FakeQuery(data, FakeMessage())
            with self.subTest(callback=data):
                self.run_async(menu.route(FakeUpdate(self.user, query=query), self.context))
        self.assertTrue(self.svc.db.health_check())

    def test_photo_is_sent_to_gemini(self) -> None:
        photo = [type("P", (), {"file_id": "photo-1"})()]
        message = FakeMessage(photo=photo, caption="ايه ده؟")
        self.run_async(chat.handle_photo(FakeUpdate(self.other, message), self.context))
        self.assertEqual(len(self.gemini.calls), 1)
        parts = self.gemini.calls[-1]["contents"][-1].parts
        inline = [part.inline_data for part in parts if getattr(part, "inline_data", None)]
        self.assertEqual(len(inline), 1)
        self.assertEqual(inline[0].mime_type, "image/jpeg")
        self.assertEqual(self.svc.db.get_counter("images_received"), 1)
        self.assertEqual(message.replies[-1][0], "أهلاً، ده رد تجريبي")

    def test_pdf_document_is_sent_to_gemini(self) -> None:
        document = type("D", (), {"file_id": "pdf-1", "mime_type": "application/pdf", "file_name": "cv.pdf"})()
        message = FakeMessage(document=document, caption="لخصلي الـ CV")
        self.run_async(chat.handle_document(FakeUpdate(self.other, message), self.context))
        parts = self.gemini.calls[-1]["contents"][-1].parts
        inline = [part.inline_data for part in parts if getattr(part, "inline_data", None)]
        self.assertEqual(inline[0].mime_type, "application/pdf")
        self.assertEqual(self.svc.db.get_counter("files_received"), 1)

    def test_txt_document_is_read(self) -> None:
        document = type("D", (), {"file_id": "txt-1", "mime_type": "text/plain", "file_name": "report.txt"})()
        message = FakeMessage(document=document)
        self.run_async(chat.handle_document(FakeUpdate(self.other, message), self.context))
        text_parts = [part.text for part in self.gemini.calls[-1]["contents"][-1].parts if part.text]
        self.assertTrue(any("المبيعات زادت" in part for part in text_parts))

    def test_docx_is_extracted(self) -> None:
        import io
        import zipfile

        from app.ai.media import extract_docx_text

        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr(
                "word/document.xml",
                "<w:document><w:body><w:p><w:r><w:t>عقد إيجار</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>المدة سنة</w:t></w:r></w:p></w:body></w:document>",
            )
        text = extract_docx_text(buffer.getvalue())
        self.assertIn("عقد إيجار", text)
        self.assertIn("المدة سنة", text)

    def test_voice_is_sent_to_gemini(self) -> None:
        voice = type("V", (), {"file_id": "voice-1", "mime_type": "audio/ogg"})()
        message = FakeMessage(voice=voice)
        self.run_async(chat.handle_voice(FakeUpdate(self.other, message), self.context))
        parts = self.gemini.calls[-1]["contents"][-1].parts
        inline = [part.inline_data for part in parts if getattr(part, "inline_data", None)]
        self.assertEqual(inline[0].mime_type, "audio/ogg")

    def test_unsupported_and_missing_files(self) -> None:
        document = type("D", (), {"file_id": "zip-1", "mime_type": "application/zip", "file_name": "a.zip"})()
        message = FakeMessage(document=document)
        self.run_async(chat.handle_document(FakeUpdate(self.other, message), self.context))
        self.assertIn("مش مدعوم", message.replies[-1][0])

        missing = FakeMessage(photo=[type("P", (), {"file_id": "nope"})()])
        self.run_async(chat.handle_photo(FakeUpdate(self.other, missing), self.context))
        self.assertIn("أنزّل", missing.replies[-1][0])
        self.assertEqual(len(self.gemini.calls), 0)

    def test_media_feature_can_be_switched_off(self) -> None:
        self.svc.settings.set_feature("images", False)
        message = FakeMessage(photo=[type("P", (), {"file_id": "photo-1"})()])
        self.run_async(chat.handle_photo(FakeUpdate(self.other, message), self.context))
        self.assertIn("مقفولة", message.replies[-1][0])
        self.assertEqual(len(self.gemini.calls), 0)

    # ------------------------------------------------------------ phase 3
    def test_broadcast_previews_then_sends(self) -> None:
        self.svc.users.register(self.other)
        self.run_async(owner.broadcast_start(FakeUpdate(self.user, FakeMessage("/broadcast")), self.context))
        self.assertEqual(self.context.user_data.get("pending"), "broadcast")

        draft = FakeMessage("إعلان مهم")
        self.run_async(chat.handle_text(FakeUpdate(self.user, draft), self.context))
        self.assertIn("معاينة", draft.replies[-1][0])

        query = FakeQuery("owner:bc:send", FakeMessage())
        self.run_async(menu.route(FakeUpdate(self.user, query=query), self.context))
        self.assertEqual(self.context.bot.copied, [(777, 11)])
        self.assertIn("خلصت", query.edited[0])

    def test_broadcast_cancel_sends_nothing(self) -> None:
        self.svc.users.register(self.other)
        self.run_async(owner.broadcast_start(FakeUpdate(self.user, FakeMessage("/broadcast")), self.context))
        self.run_async(chat.handle_text(FakeUpdate(self.user, FakeMessage("نص")), self.context))
        self.run_async(
            menu.route(FakeUpdate(self.user, query=FakeQuery("owner:bc:cancel", FakeMessage())), self.context)
        )
        self.assertEqual(self.context.bot.copied, [])

    def test_backup_creates_a_file_and_sends_it(self) -> None:
        self.svc.users.register(self.other)
        message = FakeMessage("/backup")
        self.run_async(owner.backup(FakeUpdate(self.user, message), self.context))
        self.assertTrue(message.documents_sent)
        path = Path(message.documents_sent[0]["document"])
        self.assertTrue(path.exists())
        self.assertTrue(Database.is_valid_backup(path))

    def test_restore_needs_confirmation_and_keeps_a_safety_copy(self) -> None:
        from app.db import Database as DB

        backup = DB(Path(self.tmp.name) / "backup-src.db")
        backup.upsert_user(999, "restored", "Restored")
        backup.create_conversation(999, "قديمة")
        backup.close()
        FILES["backup-db"] = (Path(self.tmp.name) / "backup-src.db").read_bytes()

        self.run_async(owner.restore_start(FakeUpdate(self.user, FakeMessage("/restore")), self.context))
        document = type(
            "D",
            (),
            {"file_id": "backup-db", "mime_type": "application/octet-stream", "file_name": "b.db"},
        )()
        message = FakeMessage(document=document)
        self.run_async(chat.handle_document(FakeUpdate(self.user, message), self.context))
        self.assertIn("تأكيد", message.replies[-1][0])
        self.assertIsNone(self.db.get_user(999))

        query = FakeQuery("owner:yes", FakeMessage())
        self.run_async(menu.route(FakeUpdate(self.user, query=query), self.context))
        self.assertIsNotNone(self.db.get_user(999))
        self.assertTrue(list((Path(self.tmp.name) / "backups").glob("bot-*.db")))

    def test_restore_rejects_a_bad_file(self) -> None:
        FILES["bad-db"] = b"not a database"
        self.run_async(owner.restore_start(FakeUpdate(self.user, FakeMessage("/restore")), self.context))
        document = type(
            "D", (), {"file_id": "bad-db", "mime_type": "application/octet-stream", "file_name": "x.db"}
        )()
        message = FakeMessage(document=document)
        self.run_async(chat.handle_document(FakeUpdate(self.user, message), self.context))
        self.assertIn("مش نسخة صحيحة", message.replies[-1][0])
        self.assertNotIn("confirm", self.context.user_data)

    def test_restart_asks_first_and_cancel_does_nothing(self) -> None:
        message = FakeMessage("/restart")
        self.run_async(owner.restart_ask(FakeUpdate(self.user, message), self.context))
        self.assertIn("متأكد", message.replies[-1][0])
        self.assertEqual(self.context.user_data["confirm"]["action"], "restart")
        self.run_async(
            menu.route(FakeUpdate(self.user, query=FakeQuery("owner:no", FakeMessage())), self.context)
        )
        self.assertNotIn("confirm", self.context.user_data)

    def test_ai_settings_buttons(self) -> None:
        self.run_async(
            menu.route(FakeUpdate(self.user, query=FakeQuery("owner:ai", FakeMessage())), self.context)
        )
        self.assertEqual(self.svc.settings.temperature(), 0.8)
        self.run_async(
            menu.route(
                FakeUpdate(self.user, query=FakeQuery("owner:ai:temperature:+", FakeMessage())),
                self.context,
            )
        )
        self.assertAlmostEqual(self.svc.settings.temperature(), 0.9, places=2)
        self.run_async(
            menu.route(
                FakeUpdate(self.user, query=FakeQuery("owner:ai:limit:-", FakeMessage())), self.context
            )
        )
        self.assertEqual(self.svc.settings.daily_limit(), 50)
        self.run_async(
            menu.route(
                FakeUpdate(self.user, query=FakeQuery("owner:ai:reset", FakeMessage())), self.context
            )
        )
        self.assertEqual(self.svc.settings.daily_limit(), 60)
        self.assertAlmostEqual(self.svc.settings.temperature(), 0.8, places=2)

    def test_assistant_admins_are_read_only(self) -> None:
        self.svc.users.register(self.other)
        self.context.args = ["777"]
        self.run_async(owner.add_admin(FakeUpdate(self.user, FakeMessage("/addadmin 777")), self.context))
        self.assertTrue(self.svc.db.is_admin(777))

        stats_message = FakeMessage("/stats")
        self.run_async(owner.stats(FakeUpdate(self.other, stats_message), self.context))
        self.assertIn("لوحة التحكم", stats_message.replies[-1][0])

        ban_message = FakeMessage("/ban 1")
        self.run_async(owner.ban(FakeUpdate(self.other, ban_message), self.context))
        self.assertIn("للمالك", ban_message.replies[-1][0])

        self.run_async(
            owner.remove_admin(FakeUpdate(self.user, FakeMessage("/removeadmin 777")), self.context)
        )
        self.assertFalse(self.svc.db.is_admin(777))

    def test_delete_my_data(self) -> None:
        self.run_async(chat.handle_text(FakeUpdate(self.other, FakeMessage("سؤال")), self.context))
        self.run_async(menu.route(FakeUpdate(self.other, query=FakeQuery("menu:deldata", FakeMessage())), self.context))
        self.run_async(menu.route(FakeUpdate(self.other, query=FakeQuery("menu:deldata:yes", FakeMessage())), self.context))
        self.assertEqual(self.svc.db.count_conversations(777), 0)
        self.assertEqual(self.svc.db.count_favorites(777), 0)


if __name__ == "__main__":
    unittest.main()
