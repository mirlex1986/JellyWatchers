"""SQLite-хранилище."""

from __future__ import annotations

import os
import sqlite3
import threading
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS items (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, type TEXT, series_name TEXT, series_id TEXT,
    season_number INTEGER, episode_number INTEGER, run_ticks INTEGER,
    library TEXT, overview TEXT, imdb_id TEXT, tmdb_id TEXT, tvdb_id TEXT, production_year INTEGER,
    genres TEXT, missing INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS people (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, image_tag TEXT
);
CREATE TABLE IF NOT EXISTS item_people (
    item_id TEXT NOT NULL, person_id TEXT NOT NULL, name TEXT NOT NULL,
    type TEXT, role TEXT, PRIMARY KEY (item_id, person_id, type)
);
CREATE INDEX IF NOT EXISTS idx_item_people_person ON item_people(person_id);
CREATE TABLE IF NOT EXISTS person_aliases (
    alias_id TEXT PRIMARY KEY, canonical_id TEXT NOT NULL,
    alias_name TEXT, source TEXT NOT NULL DEFAULT 'manual'
);
CREATE INDEX IF NOT EXISTS idx_person_aliases_canonical ON person_aliases(canonical_id);
CREATE TABLE IF NOT EXISTS person_provider_ids (
    person_id TEXT PRIMARY KEY, imdb_id TEXT, tmdb_id TEXT, tvdb_id TEXT,
    ignored INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS play_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_key TEXT NOT NULL UNIQUE,
    user_id TEXT, item_id TEXT,
    started_at TEXT NOT NULL, ended_at TEXT, last_seen_at TEXT NOT NULL,
    position_ticks INTEGER NOT NULL DEFAULT 0,
    max_position_ticks INTEGER NOT NULL DEFAULT 0,
    played_seconds REAL NOT NULL DEFAULT 0,
    completion REAL NOT NULL DEFAULT 0,
    paused INTEGER NOT NULL DEFAULT 0,
    play_method TEXT, client TEXT, device TEXT, device_id TEXT, ip TEXT,
    video_codec TEXT, audio_codec TEXT, transcode_reason TEXT,
    source TEXT NOT NULL DEFAULT 'poll'
);
CREATE INDEX IF NOT EXISTS idx_sessions_started ON play_sessions(started_at);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON play_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_item ON play_sessions(item_id);
CREATE INDEX IF NOT EXISTS idx_sessions_open ON play_sessions(ended_at);
CREATE TABLE IF NOT EXISTS session_devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    user_id TEXT,
    item_id TEXT,
    client TEXT,
    device TEXT,
    device_id TEXT,
    device_key TEXT NOT NULL,
    play_method TEXT,
    transcode INTEGER NOT NULL DEFAULT 0,
    started_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    seconds REAL NOT NULL DEFAULT 0,
    ip TEXT,
    video_codec TEXT,
    audio_codec TEXT,
    transcode_reason TEXT,
    source TEXT NOT NULL DEFAULT 'poll'
);
CREATE INDEX IF NOT EXISTS idx_session_devices_time ON session_devices(started_at);
CREATE INDEX IF NOT EXISTS idx_session_devices_session ON session_devices(session_id);
CREATE INDEX IF NOT EXISTS idx_session_devices_device ON session_devices(device_key);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, event_type TEXT,
    user_id TEXT, item_id TEXT, payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user_item_status (
    user_id    TEXT NOT NULL,
    item_id    TEXT NOT NULL,
    played     INTEGER NOT NULL DEFAULT 0,
    play_count INTEGER NOT NULL DEFAULT 0,
    last_played_at TEXT,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, item_id)
);
CREATE TABLE IF NOT EXISTS series_user_status (
    user_id        TEXT NOT NULL,
    series_id      TEXT NOT NULL,
    played         INTEGER NOT NULL DEFAULT 0,
    unplayed_count INTEGER NOT NULL DEFAULT 0,
    last_played_at TEXT,
    updated_at     TEXT NOT NULL,
    PRIMARY KEY (user_id, series_id)
);
CREATE TABLE IF NOT EXISTS catalog_items (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, type TEXT,
    series_id TEXT, series_name TEXT, season_number INTEGER, episode_number INTEGER,
    run_ticks INTEGER, library TEXT, overview TEXT, production_year INTEGER,
    genres TEXT, imdb_id TEXT, tmdb_id TEXT, tvdb_id TEXT,
    date_created TEXT, missing INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL,
    size_bytes INTEGER NOT NULL DEFAULT 0, media_path TEXT, container TEXT,
    bitrate INTEGER, media_sources_count INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_catalog_items_type ON catalog_items(type);
CREATE INDEX IF NOT EXISTS idx_catalog_items_series ON catalog_items(series_id);
CREATE INDEX IF NOT EXISTS idx_catalog_items_library ON catalog_items(library);
CREATE TABLE IF NOT EXISTS catalog_user_status (
    user_id TEXT NOT NULL, item_id TEXT NOT NULL,
    played INTEGER NOT NULL DEFAULT 0, play_count INTEGER NOT NULL DEFAULT 0,
    last_played_at TEXT, updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, item_id)
);
CREATE INDEX IF NOT EXISTS idx_catalog_status_item ON catalog_user_status(item_id);
CREATE TABLE IF NOT EXISTS catalog_people (
    item_id TEXT NOT NULL, person_id TEXT NOT NULL, name TEXT NOT NULL,
    role TEXT, position INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (item_id, person_id)
);
CREATE INDEX IF NOT EXISTS idx_catalog_people_item ON catalog_people(item_id);
CREATE INDEX IF NOT EXISTS idx_catalog_people_person ON catalog_people(person_id);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS auth_sessions (
    token_hash TEXT PRIMARY KEY, username TEXT NOT NULL,
    created_at TEXT NOT NULL, expires_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_auth_sessions_expires ON auth_sessions(expires_at);
"""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def now_iso() -> str:
    return iso(utc_now())


def parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class Store:
    def __init__(self, path: str):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(path, check_same_thread=False, timeout=30)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA busy_timeout=30000")
            self._conn.executescript(SCHEMA)
            columns = {row["name"] for row in self._conn.execute("PRAGMA table_info(items)")}
            if "missing" not in columns:
                self._conn.execute("ALTER TABLE items ADD COLUMN missing INTEGER NOT NULL DEFAULT 0")
            if "library" not in columns:
                self._conn.execute("ALTER TABLE items ADD COLUMN library TEXT")
            if "series_id" not in columns:
                self._conn.execute("ALTER TABLE items ADD COLUMN series_id TEXT")
            for column, sql_type in (
                ("overview", "TEXT"),
                ("imdb_id", "TEXT"),
                ("tmdb_id", "TEXT"),
                ("tvdb_id", "TEXT"),
                ("production_year", "INTEGER"),
                ("genres", "TEXT"),
            ):
                if column not in columns:
                    self._conn.execute(f"ALTER TABLE items ADD COLUMN {column} {sql_type}")
            for table in ("user_item_status", "series_user_status"):
                columns = {
                    row["name"]
                    for row in self._conn.execute(f"PRAGMA table_info({table})")
                }
                if "last_played_at" not in columns:
                    self._conn.execute(f"ALTER TABLE {table} ADD COLUMN last_played_at TEXT")
            columns = {
                row["name"] for row in self._conn.execute("PRAGMA table_info(catalog_items)")
            }
            for column, sql_type in (
                ("size_bytes", "INTEGER NOT NULL DEFAULT 0"),
                ("media_path", "TEXT"),
                ("container", "TEXT"),
                ("bitrate", "INTEGER"),
                ("media_sources_count", "INTEGER NOT NULL DEFAULT 0"),
            ):
                if column not in columns:
                    self._conn.execute(
                        f"ALTER TABLE catalog_items ADD COLUMN {column} {sql_type}"
                    )
            columns = {
                row["name"] for row in self._conn.execute("PRAGMA table_info(play_sessions)")
            }
            if "max_position_ticks" not in columns:
                self._conn.execute(
                    "ALTER TABLE play_sessions ADD COLUMN max_position_ticks INTEGER NOT NULL DEFAULT 0"
                )
                self._conn.execute(
                    "UPDATE play_sessions SET max_position_ticks=position_ticks"
                )
            if "paused" not in columns:
                self._conn.execute(
                    "ALTER TABLE play_sessions ADD COLUMN paused INTEGER NOT NULL DEFAULT 0"
                )
            self._conn.commit()

    def query(self, sql: str, params=()) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self._conn.execute(sql, tuple(params)).fetchall()]

    def one(self, sql: str, params=()) -> dict | None:
        with self._lock:
            row = self._conn.execute(sql, tuple(params)).fetchone()
            return dict(row) if row is not None else None

    def execute(self, sql: str, params=()) -> None:
        with self._lock:
            self._conn.execute(sql, tuple(params))
            self._conn.commit()

    def set_meta(self, key: str, value: str) -> None:
        self.execute(
            "INSERT INTO meta(key,value) VALUES(?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )

    def backup_to(self, path: str) -> None:
        """Согласованная копия базы через SQLite backup API (можно на ходу)."""
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with self._lock:
            target = sqlite3.connect(path)
            try:
                self._conn.backup(target)
            finally:
                target.close()

    def get_meta(self, key: str, default: str = "") -> str:
        row = self.one("SELECT value FROM meta WHERE key=?", (key,))
        return row["value"] if row else default

    def close(self) -> None:
        with self._lock:
            self._conn.close()
