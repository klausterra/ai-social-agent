from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .settings import settings


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db() -> None:
    path = Path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                news_title TEXT,
                news_summary TEXT,
                source_url TEXT,
                instagram_text TEXT,
                linkedin_text TEXT,
                image_url TEXT,
                instagram_post_id TEXT,
                linkedin_post_id TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                error TEXT
            );
            CREATE TABLE IF NOT EXISTS config (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                status TEXT NOT NULL,
                log TEXT
            );
            """
        )
        defaults = {
            "schedule_cron": "30 8,13,18 * * *",
            "instagram_account": "@hipercubebr",
            "instagram_account_id": "17841419039013257",
            "public_image_base": "https://imagens.hipercube.ia.br",
            "enabled": "true",
        }
        for key, value in defaults.items():
            conn.execute(
                "INSERT OR IGNORE INTO config (key, value, updated_at) VALUES (?, ?, ?)",
                (key, value, _utc_now()),
            )


@contextmanager
def get_conn():
    conn = sqlite3.connect(settings.database_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def list_posts(limit: int = 50) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM posts ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_post(post_id: int) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    return dict(row) if row else None


def insert_post(data: dict[str, Any]) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO posts (
                created_at, news_title, news_summary, source_url,
                instagram_text, linkedin_text, image_url,
                instagram_post_id, linkedin_post_id, status, error
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                _utc_now(),
                data.get("news_title"),
                data.get("news_summary"),
                data.get("source_url"),
                data.get("instagram_text"),
                data.get("linkedin_text"),
                data.get("image_url"),
                data.get("instagram_post_id"),
                data.get("linkedin_post_id"),
                data.get("status", "published"),
                data.get("error"),
            ),
        )
        return int(cur.lastrowid)


def get_all_config() -> dict[str, str]:
    with get_conn() as conn:
        rows = conn.execute("SELECT key, value FROM config").fetchall()
    return {r["key"]: r["value"] for r in rows}


def set_config(updates: dict[str, str]) -> dict[str, str]:
    now = _utc_now()
    with get_conn() as conn:
        for key, value in updates.items():
            conn.execute(
                """
                INSERT INTO config (key, value, updated_at) VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                """,
                (key, value, now),
            )
    return get_all_config()


def insert_run(status: str, log: str = "") -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO runs (started_at, status, log) VALUES (?, ?, ?)",
            (_utc_now(), status, log),
        )
        return int(cur.lastrowid)


def finish_run(run_id: int, status: str, log: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE runs SET finished_at = ?, status = ?, log = ? WHERE id = ?",
            (_utc_now(), status, log, run_id),
        )


def stats() -> dict[str, Any]:
    with get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) AS c FROM posts").fetchone()["c"]
        ok = conn.execute(
            "SELECT COUNT(*) AS c FROM posts WHERE status = 'published'"
        ).fetchone()["c"]
        failed = conn.execute(
            "SELECT COUNT(*) AS c FROM posts WHERE status = 'error'"
        ).fetchone()["c"]
        last = conn.execute(
            "SELECT * FROM posts ORDER BY id DESC LIMIT 1"
        ).fetchone()
    return {
        "total_posts": total,
        "published": ok,
        "failed": failed,
        "last_post": dict(last) if last else None,
    }


def dump_config_json() -> str:
    return json.dumps(get_all_config(), ensure_ascii=False, indent=2)
