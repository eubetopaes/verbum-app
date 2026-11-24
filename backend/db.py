import json
import os
import sqlite3
import threading
import time
from datetime import datetime, timezone

class VerbumDB:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._lock = threading.RLock()
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_schema(self):
        with self._lock, self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    password_salt TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL,
                    revoked INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    ip TEXT,
                    user_agent TEXT,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS password_resets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    code_hash TEXT NOT NULL,
                    expires_at INTEGER NOT NULL,
                    used INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS user_data (
                    user_id INTEGER NOT NULL,
                    day_key TEXT NOT NULL,
                    highlights_json TEXT NOT NULL DEFAULT '[]',
                    notes_json TEXT NOT NULL DEFAULT '{}',
                    commitments_json TEXT NOT NULL DEFAULT '{}',
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (user_id, day_key),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS user_preferences (
                    user_id INTEGER PRIMARY KEY,
                    font_size TEXT NOT NULL DEFAULT 'md',
                    vesper_mode INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    event TEXT NOT NULL,
                    ip TEXT,
                    detail TEXT,
                    created_at TEXT NOT NULL
                );
            """)

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(timezone.utc).isoformat()

    def health_check(self) -> bool:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT 1 AS ok").fetchone()
            return bool(row and row["ok"] == 1)

    def create_user(self, name: str, email: str, pw_hash: str, pw_salt: str) -> dict | None:
        now = self._now_iso()
        with self._lock, self._connect() as conn:
            try:
                cur = conn.execute(
                    "INSERT INTO users (name, email, password_hash, password_salt, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (name, email, pw_hash, pw_salt, now, now),
                )
                uid = cur.lastrowid
                conn.execute(
                    "INSERT INTO user_preferences (user_id, font_size, vesper_mode, updated_at) VALUES (?, 'md', 0, ?)",
                    (uid, now),
                )
                return {"id": uid, "name": name, "email": email, "created_at": now}
            except sqlite3.IntegrityError:
                return None

    def get_user_by_email(self, email: str) -> dict | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            return dict(row) if row else None

    def get_user_by_id(self, user_id: int) -> dict | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT id, name, email, created_at, updated_at FROM users WHERE id = ?", (user_id,)).fetchone()
            return dict(row) if row else None

    def create_session(self, token_hash: str, user_id: int, expires_at: int, ip: str, ua: str):
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO sessions (token_hash, user_id, expires_at, revoked, created_at, ip, user_agent) VALUES (?, ?, ?, 0, ?, ?, ?)",
                (token_hash, user_id, expires_at, self._now_iso(), ip, ua[:180]),
            )

    def is_session_active(self, token_hash: str, user_id: int) -> bool:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT expires_at, revoked FROM sessions WHERE token_hash = ? AND user_id = ?",
                (token_hash, user_id),
            ).fetchone()
            if not row or row["revoked"] == 1:
                return False
            return int(row["expires_at"]) > int(time.time())

    def revoke_session(self, token_hash: str):
        with self._lock, self._connect() as conn:
            conn.execute("UPDATE sessions SET revoked = 1 WHERE token_hash = ?", (token_hash,))

    def revoke_all_sessions(self, user_id: int):
        with self._lock, self._connect() as conn:
            conn.execute("UPDATE sessions SET revoked = 1 WHERE user_id = ?", (user_id,))

    def create_password_reset(self, user_id: int, code_hash: str, ttl_seconds: int = 900):
        exp = int(time.time()) + ttl_seconds
        with self._lock, self._connect() as conn:
            conn.execute("UPDATE password_resets SET used = 1 WHERE user_id = ? AND used = 0", (user_id,))
            conn.execute(
                "INSERT INTO password_resets (user_id, code_hash, expires_at, used, created_at) VALUES (?, ?, ?, 0, ?)",
                (user_id, code_hash, exp, self._now_iso()),
            )

    def consume_password_reset(self, user_id: int, code_hash: str, new_hash: str, new_salt: str) -> bool:
        now_ts = int(time.time())
        now_iso = self._now_iso()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT id FROM password_resets WHERE user_id = ? AND code_hash = ? AND used = 0 AND expires_at > ? ORDER BY id DESC LIMIT 1",
                (user_id, code_hash, now_ts),
            ).fetchone()
            if not row:
                return False
            conn.execute("UPDATE password_resets SET used = 1 WHERE id = ?", (row["id"],))
            conn.execute(
                "UPDATE users SET password_hash = ?, password_salt = ?, updated_at = ? WHERE id = ?",
                (new_hash, new_salt, now_iso, user_id),
            )
            conn.execute("UPDATE sessions SET revoked = 1 WHERE user_id = ?", (user_id,))
            return True

    def delete_user(self, user_id: int) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            return cur.rowcount > 0

    def upsert_day_data(self, user_id: int, day_key: str, highlights: list, notes: dict, commitments: dict):
        now = self._now_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO user_data (user_id, day_key, highlights_json, notes_json, commitments_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id, day_key) DO UPDATE SET
                    highlights_json = excluded.highlights_json,
                    notes_json = excluded.notes_json,
                    commitments_json = excluded.commitments_json,
                    updated_at = excluded.updated_at
                """,
                (
                    user_id,
                    day_key,
                    json.dumps(highlights, ensure_ascii=False),
                    json.dumps(notes, ensure_ascii=False),
                    json.dumps(commitments, ensure_ascii=False),
                    now,
                ),
            )

    def get_preferences(self, user_id: int) -> dict:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT font_size, vesper_mode FROM user_preferences WHERE user_id = ?", (user_id,)).fetchone()
            if not row:
                return {"fontSize": "md", "vesperMode": False}
            return {"fontSize": row["font_size"], "vesperMode": bool(row["vesper_mode"])}

    def set_preferences(self, user_id: int, font_size: str, vesper_mode: bool):
        now = self._now_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO user_preferences (user_id, font_size, vesper_mode, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    font_size = excluded.font_size,
                    vesper_mode = excluded.vesper_mode,
                    updated_at = excluded.updated_at
                """,
                (user_id, font_size, 1 if vesper_mode else 0, now),
            )

    def get_all_user_sync(self, user_id: int) -> dict:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT day_key, highlights_json, notes_json, commitments_json FROM user_data WHERE user_id = ?", (user_id,)).fetchall()
            highlighted = {}
            notes = {}
            commitments = {}
            for r in rows:
                dk = r["day_key"]
                highlighted[dk] = json.loads(r["highlights_json"])
                notes[dk] = json.loads(r["notes_json"])
                commitments[dk] = json.loads(r["commitments_json"])
            return {
                "highlightedVerses": highlighted,
                "notes": notes,
                "commitments": commitments,
                "preferences": self.get_preferences(user_id),
            }

    def write_audit(self, user_id: int | None, event: str, ip: str, detail: str = ""):
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO audit_logs (user_id, event, ip, detail, created_at) VALUES (?, ?, ?, ?, ?)",
                (user_id, event, ip, detail[:240], self._now_iso()),
            )

    def backup_to(self, dest_path: str):
        os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
        with self._lock, self._connect() as src, sqlite3.connect(dest_path) as dst:
            src.backup(dst)
