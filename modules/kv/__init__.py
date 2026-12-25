"""`kv` modülü: SQLite tabanlı kalıcı JSON anahtar-değer deposu (`<app.data_dir>/kv.db`)."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Optional

__version__ = "1.0.0"
_DB_PATH: Optional[Path] = None
_LOCK = threading.Lock()


def _conn() -> sqlite3.Connection:
    if _DB_PATH is None:
        raise RuntimeError("kv modülü henüz başlatılmadı (register çağrılmadı)")
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(_DB_PATH))
    con.execute("CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT NOT NULL, updated REAL NOT NULL)")
    return con


def get(key: str, default: Any = None) -> Any:
    with _LOCK, _conn() as con:
        row = con.execute("SELECT v FROM kv WHERE k = ?", (key,)).fetchone()
        return json.loads(row[0]) if row is not None else default


def set(key: str, value: Any) -> bool:
    raw = json.dumps(value, ensure_ascii=False)
    with _LOCK, _conn() as con:
        con.execute(
            "INSERT INTO kv(k, v, updated) VALUES (?, ?, ?) "
            "ON CONFLICT(k) DO UPDATE SET v=excluded.v, updated=excluded.updated",
            (key, raw, time.time()),
        )
    return True


def delete(key: str) -> bool:
    with _LOCK, _conn() as con:
        cur = con.execute("DELETE FROM kv WHERE k = ?", (key,))
        return cur.rowcount > 0


def list_keys(prefix: str = "") -> list[str]:
    with _LOCK, _conn() as con:
        if prefix:
            rows = con.execute("SELECT k FROM kv WHERE k LIKE ? ORDER BY k", (prefix + "%",)).fetchall()
        else:
            rows = con.execute("SELECT k FROM kv ORDER BY k").fetchall()
        return [r[0] for r in rows]


def clear() -> int:
    with _LOCK, _conn() as con:
        cur = con.execute("DELETE FROM kv")
        return cur.rowcount


def register(api) -> None:
    global _DB_PATH
    _DB_PATH = Path(api.app.data_dir) / "kv.db"
    for fn in (get, set, delete, list_keys, clear):
        api.bind(fn)
