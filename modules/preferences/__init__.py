"""`preferences` modülü: masaüstü ve mobil (FW_DATA_DIR uyumlu) hafif JSON tercih deposu."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

__version__ = "1.0.0"
_SAFE_NS = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")


def _prefs_file(namespace: str = "default") -> Path:
    ns = str(namespace or "default")
    if not _SAFE_NS.match(ns):
        raise ValueError(f"Geçersiz namespace: {ns!r}")
    base = os.environ.get("FW_DATA_DIR") or str(Path.home() / ".spectra" / "preferences")
    root = Path(base) / "preferences"
    root.mkdir(parents=True, exist_ok=True)
    return root / f"{ns}.json"


def _load(namespace: str) -> dict[str, Any]:
    p = _prefs_file(namespace)
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save(namespace: str, data: dict[str, Any]) -> None:
    p = _prefs_file(namespace)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(p)


def get(key: str, default: Any = None, namespace: str = "default") -> Any:
    return _load(namespace).get(str(key), default)


def set(key: str, value: Any, namespace: str = "default") -> dict[str, Any]:
    data = _load(namespace)
    data[str(key)] = value
    _save(namespace, data)
    return {"ok": True, "key": str(key)}


def remove(key: str, namespace: str = "default") -> dict[str, Any]:
    data = _load(namespace)
    existed = str(key) in data
    data.pop(str(key), None)
    if existed:
        _save(namespace, data)
    return {"removed": existed, "key": str(key)}


def all(namespace: str = "default") -> dict[str, Any]:
    return _load(namespace)


def clear(namespace: str = "default") -> dict[str, Any]:
    p = _prefs_file(namespace)
    if p.is_file():
        p.unlink()
    return {"cleared": True, "namespace": namespace}


def register(api) -> None:
    for fn in (get, set, remove, all, clear):
        api.bind(fn)
