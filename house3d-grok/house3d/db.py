import json
import os
import sqlite3
from pathlib import Path
from typing import Any


def _db_path() -> Path:
    raw = os.getenv("DB_PATH", "").strip()
    if raw:
        path = Path(raw)
    else:
        path = Path(__file__).resolve().parent / "data" / "house3d.db"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt TEXT NOT NULL,
                plan_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def save_plan(prompt: str, plan: dict[str, Any]) -> int:
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO plans (prompt, plan_json) VALUES (?, ?)",
            (prompt, json.dumps(plan)),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_plans(limit: int = 20) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, prompt, plan_json, created_at FROM plans ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    result = []
    for r in rows:
        result.append(
            {
                "id": r["id"],
                "prompt": r["prompt"],
                "plan": json.loads(r["plan_json"]),
                "created_at": r["created_at"],
            }
        )
    return result
