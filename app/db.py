"""SQLite storage for users, chats, messages, favorites, settings and logs."""

from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id        INTEGER PRIMARY KEY,
    username       TEXT,
    first_name     TEXT,
    language       TEXT    NOT NULL DEFAULT 'ar',
    persona        TEXT    NOT NULL DEFAULT 'default',
    style          TEXT    NOT NULL DEFAULT 'normal',
    answer_length  TEXT    NOT NULL DEFAULT 'medium',
    memory_enabled INTEGER NOT NULL DEFAULT 1,
    is_blocked     INTEGER NOT NULL DEFAULT 0,
    block_reason   TEXT,
    messages_count INTEGER NOT NULL DEFAULT 0,
    ai_requests    INTEGER NOT NULL DEFAULT 0,
    created_at     TEXT    NOT NULL,
    last_seen_at   TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS conversations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    title      TEXT    NOT NULL,
    is_active  INTEGER NOT NULL DEFAULT 1,
    pinned     INTEGER NOT NULL DEFAULT 0,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT    NOT NULL,
    updated_at TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_conv_user ON conversations (user_id, is_deleted, updated_at);

CREATE TABLE IF NOT EXISTS messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL,
    conversation_id INTEGER NOT NULL,
    role            TEXT    NOT NULL,
    content         TEXT    NOT NULL,
    model           TEXT,
    is_deleted      INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_msg_conv ON messages (conversation_id, id);
CREATE INDEX IF NOT EXISTS idx_msg_user ON messages (user_id, id);

CREATE TABLE IF NOT EXISTS favorites (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    message_id INTEGER,
    content    TEXT    NOT NULL,
    created_at TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_fav_user ON favorites (user_id, id);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS usage (
    user_id  INTEGER NOT NULL,
    day      TEXT    NOT NULL,
    requests INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, day)
);

CREATE TABLE IF NOT EXISTS counters (
    name  TEXT PRIMARY KEY,
    value INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS admin_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    admin_id   INTEGER NOT NULL,
    action     TEXT    NOT NULL,
    details    TEXT,
    created_at TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS admins (
    user_id    INTEGER PRIMARY KEY,
    level      TEXT    NOT NULL DEFAULT 'limited',
    added_by   INTEGER,
    created_at TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS error_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER,
    where_from TEXT,
    message    TEXT    NOT NULL,
    created_at TEXT    NOT NULL
);
"""

USER_FIELDS = {
    "username",
    "first_name",
    "language",
    "persona",
    "style",
    "answer_length",
    "memory_enabled",
    "is_blocked",
    "block_reason",
    "messages_count",
    "ai_requests",
    "last_seen_at",
}


class Database:
    """A small wrapper around one SQLite connection guarded by a lock."""

    def __init__(self, path: str | Path, tz: str = "Africa/Cairo") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._tz = ZoneInfo(tz)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        with self._lock:
            self._conn.executescript(SCHEMA)
            self._conn.commit()

    # ---------------------------------------------------------------- helpers
    def now(self) -> str:
        return datetime.now(self._tz).isoformat(timespec="seconds")

    def today(self) -> str:
        return datetime.now(self._tz).date().isoformat()

    def days_ago(self, days: int) -> str:
        return (datetime.now(self._tz) - timedelta(days=days)).isoformat(timespec="seconds")

    def _fetchone(self, sql: str, params: tuple = ()) -> sqlite3.Row | None:
        with self._lock:
            return self._conn.execute(sql, params).fetchone()

    def _fetchall(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        with self._lock:
            return list(self._conn.execute(sql, params).fetchall())

    def _write(self, sql: str, params: tuple = ()) -> int:
        with self._lock:
            cur = self._conn.execute(sql, params)
            self._conn.commit()
            return int(cur.lastrowid or 0)

    def _scalar(self, sql: str, params: tuple = (), default: int = 0) -> int:
        row = self._fetchone(sql, params)
        if row is None or row[0] is None:
            return default
        return int(row[0])

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # ------------------------------------------------------------------ users
    def upsert_user(
        self, user_id: int, username: str | None, first_name: str | None, default_language: str = "ar"
    ) -> sqlite3.Row:
        now = self.now()
        with self._lock:
            row = self._conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
            if row is None:
                self._conn.execute(
                    "INSERT INTO users (user_id, username, first_name, language, created_at, last_seen_at)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (user_id, username, first_name, default_language, now, now),
                )
            else:
                self._conn.execute(
                    "UPDATE users SET username = ?, first_name = ?, last_seen_at = ? WHERE user_id = ?",
                    (username, first_name, now, user_id),
                )
            self._conn.commit()
            return self._conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()

    def get_user(self, user_id: int) -> sqlite3.Row | None:
        return self._fetchone("SELECT * FROM users WHERE user_id = ?", (user_id,))

    def update_user(self, user_id: int, **fields: object) -> None:
        clean = {k: v for k, v in fields.items() if k in USER_FIELDS}
        if not clean:
            return
        assignments = ", ".join(f"{key} = ?" for key in clean)
        self._write(f"UPDATE users SET {assignments} WHERE user_id = ?", (*clean.values(), user_id))

    def block_user(self, user_id: int, reason: str | None = None) -> None:
        self.update_user(user_id, is_blocked=1, block_reason=reason)

    def unblock_user(self, user_id: int) -> None:
        self.update_user(user_id, is_blocked=0, block_reason=None)

    def list_users(self, limit: int = 20, offset: int = 0) -> list[sqlite3.Row]:
        return self._fetchall(
            "SELECT * FROM users ORDER BY last_seen_at DESC LIMIT ? OFFSET ?", (limit, offset)
        )

    def count_users(self) -> int:
        return self._scalar("SELECT COUNT(*) FROM users")

    def count_active(self, days: int = 7) -> int:
        return self._scalar("SELECT COUNT(*) FROM users WHERE last_seen_at >= ?", (self.days_ago(days),))

    def count_new(self, days: int = 1) -> int:
        return self._scalar("SELECT COUNT(*) FROM users WHERE created_at >= ?", (self.days_ago(days),))

    def count_blocked(self) -> int:
        return self._scalar("SELECT COUNT(*) FROM users WHERE is_blocked = 1")

    def delete_user_data(self, user_id: int) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM messages WHERE user_id = ?", (user_id,))
            self._conn.execute("DELETE FROM favorites WHERE user_id = ?", (user_id,))
            self._conn.execute("DELETE FROM conversations WHERE user_id = ?", (user_id,))
            self._conn.execute("DELETE FROM usage WHERE user_id = ?", (user_id,))
            self._conn.execute(
                "UPDATE users SET messages_count = 0, ai_requests = 0 WHERE user_id = ?", (user_id,)
            )
            self._conn.commit()

    # ---------------------------------------------------------- conversations
    def create_conversation(self, user_id: int, title: str = "محادثة جديدة") -> int:
        now = self.now()
        with self._lock:
            self._conn.execute(
                "UPDATE conversations SET is_active = 0 WHERE user_id = ? AND is_active = 1", (user_id,)
            )
            self._conn.commit()
        return self._write(
            "INSERT INTO conversations (user_id, title, is_active, created_at, updated_at)"
            " VALUES (?, ?, 1, ?, ?)",
            (user_id, title[:80], now, now),
        )

    def get_active_conversation(self, user_id: int) -> sqlite3.Row | None:
        return self._fetchone(
            "SELECT * FROM conversations WHERE user_id = ? AND is_active = 1 AND is_deleted = 0"
            " ORDER BY id DESC LIMIT 1",
            (user_id,),
        )

    def get_conversation(self, conv_id: int, user_id: int | None = None) -> sqlite3.Row | None:
        if user_id is None:
            return self._fetchone(
                "SELECT * FROM conversations WHERE id = ? AND is_deleted = 0", (conv_id,)
            )
        return self._fetchone(
            "SELECT * FROM conversations WHERE id = ? AND user_id = ? AND is_deleted = 0",
            (conv_id, user_id),
        )

    def list_conversations(self, user_id: int, limit: int = 8, offset: int = 0) -> list[sqlite3.Row]:
        return self._fetchall(
            "SELECT * FROM conversations WHERE user_id = ? AND is_deleted = 0"
            " ORDER BY pinned DESC, updated_at DESC LIMIT ? OFFSET ?",
            (user_id, limit, offset),
        )

    def count_conversations(self, user_id: int | None = None) -> int:
        if user_id is None:
            return self._scalar("SELECT COUNT(*) FROM conversations WHERE is_deleted = 0")
        return self._scalar(
            "SELECT COUNT(*) FROM conversations WHERE user_id = ? AND is_deleted = 0", (user_id,)
        )

    def touch_conversation(self, conv_id: int) -> None:
        self._write("UPDATE conversations SET updated_at = ? WHERE id = ?", (self.now(), conv_id))

    def rename_conversation(self, conv_id: int, title: str) -> None:
        self._write("UPDATE conversations SET title = ? WHERE id = ?", (title[:80], conv_id))

    def delete_conversation(self, conv_id: int, user_id: int) -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE conversations SET is_deleted = 1, is_active = 0 WHERE id = ? AND user_id = ?",
                (conv_id, user_id),
            )
            self._conn.commit()

    def delete_all_conversations(self, user_id: int) -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE conversations SET is_deleted = 1, is_active = 0 WHERE user_id = ?", (user_id,)
            )
            self._conn.execute("DELETE FROM messages WHERE user_id = ?", (user_id,))
            self._conn.commit()

    # --------------------------------------------------------------- messages
    def add_message(
        self, user_id: int, conv_id: int, role: str, content: str, model: str | None = None
    ) -> int:
        now = self.now()
        msg_id = self._write(
            "INSERT INTO messages (user_id, conversation_id, role, content, model, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, conv_id, role, content, model, now),
        )
        if role == "user":
            self._write(
                "UPDATE users SET messages_count = messages_count + 1 WHERE user_id = ?", (user_id,)
            )
            self.incr_counter("total_messages")
        self.touch_conversation(conv_id)
        return msg_id

    def get_messages(self, conv_id: int, limit: int = 20) -> list[sqlite3.Row]:
        rows = self._fetchall(
            "SELECT * FROM messages WHERE conversation_id = ? AND is_deleted = 0"
            " ORDER BY id DESC LIMIT ?",
            (conv_id, limit),
        )
        return list(reversed(rows))

    def get_last_message(self, conv_id: int, role: str | None = None) -> sqlite3.Row | None:
        if role is None:
            return self._fetchone(
                "SELECT * FROM messages WHERE conversation_id = ? AND is_deleted = 0"
                " ORDER BY id DESC LIMIT 1",
                (conv_id,),
            )
        return self._fetchone(
            "SELECT * FROM messages WHERE conversation_id = ? AND role = ? AND is_deleted = 0"
            " ORDER BY id DESC LIMIT 1",
            (conv_id, role),
        )

    def soft_delete_message(self, msg_id: int) -> None:
        self._write("UPDATE messages SET is_deleted = 1 WHERE id = ?", (msg_id,))

    def count_messages(self) -> int:
        return self._scalar("SELECT COUNT(*) FROM messages WHERE role = 'user' AND is_deleted = 0")

    def count_user_messages(self, user_id: int) -> int:
        return self._scalar(
            "SELECT COUNT(*) FROM messages WHERE user_id = ? AND role = 'user' AND is_deleted = 0",
            (user_id,),
        )

    def search_messages(self, user_id: int, query: str, limit: int = 10) -> list[sqlite3.Row]:
        escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        return self._fetchall(
            "SELECT m.*, c.title AS conv_title FROM messages m"
            " JOIN conversations c ON c.id = m.conversation_id"
            " WHERE m.user_id = ? AND m.is_deleted = 0 AND c.is_deleted = 0"
            " AND m.content LIKE ? ESCAPE '\\' ORDER BY m.id DESC LIMIT ?",
            (user_id, pattern, limit),
        )

    # -------------------------------------------------------------- favorites
    def add_favorite(self, user_id: int, content: str, message_id: int | None = None) -> int:
        return self._write(
            "INSERT INTO favorites (user_id, message_id, content, created_at) VALUES (?, ?, ?, ?)",
            (user_id, message_id, content, self.now()),
        )

    def list_favorites(self, user_id: int, limit: int = 10) -> list[sqlite3.Row]:
        return self._fetchall(
            "SELECT * FROM favorites WHERE user_id = ? ORDER BY id DESC LIMIT ?", (user_id, limit)
        )

    def count_favorites(self, user_id: int) -> int:
        return self._scalar("SELECT COUNT(*) FROM favorites WHERE user_id = ?", (user_id,))

    def delete_favorite(self, fav_id: int, user_id: int) -> None:
        self._write("DELETE FROM favorites WHERE id = ? AND user_id = ?", (fav_id, user_id))

    # --------------------------------------------------------------- settings
    def get_setting(self, key: str, default: str = "") -> str:
        row = self._fetchone("SELECT value FROM settings WHERE key = ?", (key,))
        return default if row is None else str(row["value"])

    def set_setting(self, key: str, value: str) -> None:
        self._write(
            "INSERT INTO settings (key, value) VALUES (?, ?)"
            " ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value)),
        )

    def all_settings(self) -> dict[str, str]:
        return {str(row["key"]): str(row["value"]) for row in self._fetchall("SELECT * FROM settings")}

    # ------------------------------------------------------------------ usage
    def bump_usage(self, user_id: int, day: str | None = None) -> int:
        day = day or self.today()
        self._write(
            "INSERT INTO usage (user_id, day, requests) VALUES (?, ?, 1)"
            " ON CONFLICT(user_id, day) DO UPDATE SET requests = requests + 1",
            (user_id, day),
        )
        return self.get_usage(user_id, day)

    def get_usage(self, user_id: int, day: str | None = None) -> int:
        day = day or self.today()
        return self._scalar("SELECT requests FROM usage WHERE user_id = ? AND day = ?", (user_id, day))

    def bump_ai_requests(self, user_id: int) -> None:
        self._write("UPDATE users SET ai_requests = ai_requests + 1 WHERE user_id = ?", (user_id,))
        self.incr_counter("ai_requests")

    # --------------------------------------------------------------- counters
    def incr_counter(self, name: str, amount: int = 1) -> int:
        self._write(
            "INSERT INTO counters (name, value) VALUES (?, ?)"
            " ON CONFLICT(name) DO UPDATE SET value = value + excluded.value",
            (name, amount),
        )
        return self.get_counter(name)

    def get_counter(self, name: str) -> int:
        return self._scalar("SELECT value FROM counters WHERE name = ?", (name,))

    # ------------------------------------------------------------------- logs
    def log_admin(self, admin_id: int, action: str, details: str = "") -> None:
        self._write(
            "INSERT INTO admin_log (admin_id, action, details, created_at) VALUES (?, ?, ?, ?)",
            (admin_id, action, details[:500], self.now()),
        )

    def recent_admin_logs(self, limit: int = 10) -> list[sqlite3.Row]:
        return self._fetchall("SELECT * FROM admin_log ORDER BY id DESC LIMIT ?", (limit,))

    def log_error(self, user_id: int | None, where_from: str, message: str) -> None:
        self._write(
            "INSERT INTO error_log (user_id, where_from, message, created_at) VALUES (?, ?, ?, ?)",
            (user_id, where_from[:80], message[:2000], self.now()),
        )

    def recent_errors(self, limit: int = 5) -> list[sqlite3.Row]:
        return self._fetchall("SELECT * FROM error_log ORDER BY id DESC LIMIT ?", (limit,))

    # ------------------------------------------------------------------ stats
    def stats_summary(self) -> dict[str, int]:
        return {
            "total_users": self.count_users(),
            "active_7d": self.count_active(7),
            "new_today": self.count_new(1),
            "new_week": self.count_new(7),
            "total_messages": self.count_messages(),
            "ai_requests": self.get_counter("ai_requests"),
            "conversations": self.count_conversations(),
            "blocked": self.count_blocked(),
            "files": self.get_counter("files_received"),
            "images": self.get_counter("images_received"),
        }

    # ----------------------------------------------------------------- admins
    def add_admin(self, user_id: int, added_by: int | None = None, level: str = "limited") -> None:
        self._write(
            "INSERT INTO admins (user_id, level, added_by, created_at) VALUES (?, ?, ?, ?)"
            " ON CONFLICT(user_id) DO UPDATE SET level = excluded.level",
            (user_id, level, added_by, self.now()),
        )

    def remove_admin(self, user_id: int) -> None:
        self._write("DELETE FROM admins WHERE user_id = ?", (user_id,))

    def list_admins(self) -> list[sqlite3.Row]:
        return self._fetchall("SELECT * FROM admins ORDER BY created_at")

    def is_admin(self, user_id: int) -> bool:
        return self._fetchone("SELECT 1 FROM admins WHERE user_id = ?", (user_id,)) is not None

    # ---------------------------------------------------------------- broadcast
    def list_user_ids(self, include_blocked: bool = False) -> list[int]:
        if include_blocked:
            rows = self._fetchall("SELECT user_id FROM users ORDER BY user_id")
        else:
            rows = self._fetchall("SELECT user_id FROM users WHERE is_blocked = 0 ORDER BY user_id")
        return [int(row["user_id"]) for row in rows]

    # ----------------------------------------------------- backup and restore
    def backup_to(self, directory: str | Path) -> Path:
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(self._tz).strftime("%Y%m%d-%H%M%S")
        target = directory / f"bot-{stamp}.db"
        destination = sqlite3.connect(str(target))
        try:
            with self._lock:
                self._conn.backup(destination)
        finally:
            destination.close()
        return target

    def restore_from(self, path: str | Path) -> None:
        source = sqlite3.connect(str(path))
        try:
            with self._lock:
                source.backup(self._conn)
        finally:
            source.close()

    def integrity_check(self) -> str:
        row = self._fetchone("PRAGMA integrity_check")
        return str(row[0]) if row is not None else "unknown"

    @staticmethod
    def count_in_backup(path: str | Path) -> tuple[int, int]:
        """(users, conversations) inside a backup file, for the restore preview."""
        try:
            conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
            try:
                users = int(conn.execute("SELECT COUNT(*) FROM users").fetchone()[0])
                chats = int(conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0])
            finally:
                conn.close()
        except sqlite3.Error:
            return 0, 0
        return users, chats

    @staticmethod
    def is_valid_backup(path: str | Path) -> bool:
        try:
            conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
            try:
                names = {
                    str(row[0])
                    for row in conn.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'table'"
                    ).fetchall()
                }
            finally:
                conn.close()
        except sqlite3.Error:
            return False
        return {"users", "messages", "conversations"}.issubset(names)

    def health_check(self) -> bool:
        try:
            self._scalar("SELECT COUNT(*) FROM users")
            return True
        except sqlite3.Error:
            return False
