"""`settings` modülü: nokta-yollu (dot-path) kalıcı JSON uygulama ayarları."""
from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Any

__version__ = "1.0.0"
_LOCK = threading.RLock()
_FILE: Path | None = None
_DEFAULTS: dict[str, Any] = {}


def _path() -> Path:
    if _FILE is None:
        raise RuntimeError("settings modülü başlatılmadı")
    return _FILE


def _load() -> dict[str, Any]:
    p = _path()
    if not p.is_file():
        return json.loads(json.dumps(_DEFAULTS))
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(data: dict[str, Any]) -> None:
    p = _path()
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".settings-", suffix=".tmp", dir=str(p.parent))
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, p)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def configure(path: str | Path, defaults: dict[str, Any] | None = None) -> None:
    global _FILE, _DEFAULTS
    with _LOCK:
        _FILE = Path(path)
        _DEFAULTS = dict(defaults or {})


def get(key: str, default: Any = None) -> Any:
    with _LOCK:
        cur: Any = _load()
        for part in key.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                return default
        return cur


def set(key: str, value: Any) -> Any:
    parts = [p for p in key.split(".") if p]
    if not parts:
        raise ValueError("geçersiz ayar anahtarı")
    with _LOCK:
        data = _load()
        cur = data
        for part in parts[:-1]:
            if not isinstance(cur.get(part), dict):
                cur[part] = {}
            cur = cur[part]
        cur[parts[-1]] = value
        _save(data)
        return value


def delete(key: str) -> bool:
    parts = [p for p in key.split(".") if p]
    if not parts:
        return False
    with _LOCK:
        data = _load()
        cur: Any = data
        for part in parts[:-1]:
            if not isinstance(cur, dict) or part not in cur:
                return False
            cur = cur[part]
        if isinstance(cur, dict) and parts[-1] in cur:
            del cur[parts[-1]]
            _save(data)
            return True
        return False


def get_all() -> dict[str, Any]:
    with _LOCK:
        return _load()


def reset() -> dict[str, Any]:
    with _LOCK:
        data = json.loads(json.dumps(_DEFAULTS))
        _save(data)
        return data


def register(api) -> None:
    configure(Path(api.app.data_dir) / "settings.json")
    for fn in (get, set, delete, get_all, reset):
        api.bind(fn)
