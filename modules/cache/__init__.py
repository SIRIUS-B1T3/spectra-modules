"""`cache` modülü: masaüstü ve mobil uygulamalar için TTL destekli kalıcı önbellek."""
from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

__version__ = "1.0.0"
_LOCK = threading.RLock()
_FILE: Path | None = None


def configure(path: str | Path) -> None:
    global _FILE
    with _LOCK:
        _FILE = Path(path)


def _path() -> Path:
    if _FILE is None:
        raise RuntimeError("cache modülü başlatılmadı")
    return _FILE


def _load() -> dict[str, dict[str, Any]]:
    p = _path()
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(data: dict[str, dict[str, Any]]) -> None:
    p = _path()
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".cache-", suffix=".tmp", dir=str(p.parent))
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, p)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def set(key: str, value: Any, ttl_seconds: float | None = None) -> dict[str, Any]:
    if not key:
        raise ValueError("boş önbellek anahtarı")
    exp = (time.time() + float(ttl_seconds)) if ttl_seconds is not None else None
    with _LOCK:
        data = _load()
        data[key] = {"v": value, "exp": exp}
        _save(data)
    return {"key": key, "expires_at": exp}


def get(key: str, default: Any = None) -> Any:
    now = time.time()
    with _LOCK:
        data = _load()
        rec = data.get(key)
        if not isinstance(rec, dict):
            return default
        exp = rec.get("exp")
        if exp is not None and now >= float(exp):
            del data[key]
            _save(data)
            return default
        return rec.get("v", default)


def delete(key: str) -> bool:
    with _LOCK:
        data = _load()
        if key in data:
            del data[key]
            _save(data)
            return True
        return False


def prune() -> int:
    now = time.time()
    with _LOCK:
        data = _load()
        expired = [k for k, r in data.items() if isinstance(r, dict) and r.get("exp") is not None and now >= float(r["exp"])]
        for k in expired:
            del data[k]
        if expired:
            _save(data)
        return len(expired)


def clear() -> int:
    with _LOCK:
        data = _load()
        n = len(data)
        _save({})
        return n


def stats() -> dict[str, Any]:
    now = time.time()
    with _LOCK:
        data = _load()
        active = sum(1 for r in data.values() if isinstance(r, dict) and (r.get("exp") is None or now < float(r["exp"])))
        p = _path()
        return {"entries": len(data), "active": active, "bytes": p.stat().st_size if p.is_file() else 0}


def register(api) -> None:
    configure(Path(api.app.data_dir) / "ttl_cache.json")
    for fn in (get, set, delete, prune, clear, stats):
        api.bind(fn)
