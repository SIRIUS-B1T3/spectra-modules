"""`log` modülü: dönüşümlü (rotating) yapılandırılmış JSONL uygulama günlükçüsü."""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any

__version__ = "1.0.0"
_LOCK = threading.RLock()
_FILE: Path | None = None
_MAX_BYTES = 2 * 1024 * 1024
_LEVELS = frozenset({"debug", "info", "warn", "error"})


def configure(path: str | Path, max_bytes: int = 2 * 1024 * 1024) -> None:
    global _FILE, _MAX_BYTES
    with _LOCK:
        _FILE = Path(path)
        _MAX_BYTES = max(4096, int(max_bytes))


def _path() -> Path:
    if _FILE is None:
        raise RuntimeError("log modülü başlatılmadı")
    return _FILE


def _rotate_if_needed(p: Path) -> None:
    if p.is_file() and p.stat().st_size >= _MAX_BYTES:
        bak = p.with_suffix(p.suffix + ".1")
        if bak.exists():
            bak.unlink()
        p.replace(bak)


def write(level: str, message: str, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    lvl = level.lower().strip()
    if lvl not in _LEVELS:
        raise ValueError(f"geçersiz günlük düzeyi: {level!r}")
    entry: dict[str, Any] = {"ts": round(time.time(), 3), "level": lvl, "message": str(message)}
    if extra is not None:
        entry["extra"] = extra
    line = json.dumps(entry, ensure_ascii=False) + "\n"
    with _LOCK:
        p = _path()
        p.parent.mkdir(parents=True, exist_ok=True)
        _rotate_if_needed(p)
        with p.open("a", encoding="utf-8") as fh:
            fh.write(line)
    return entry


def read_tail(limit: int = 100) -> list[dict[str, Any]]:
    n = max(1, min(int(limit), 2000))
    with _LOCK:
        p = _path()
        if not p.is_file():
            return []
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()[-n:]
    out: list[dict[str, Any]] = []
    for ln in lines:
        try:
            out.append(json.loads(ln))
        except ValueError:
            pass
    return out


def clear() -> bool:
    with _LOCK:
        p = _path()
        if p.is_file():
            p.unlink()
            return True
        return False


def log_path() -> str:
    return str(_path())


def register(api) -> None:
    configure(Path(api.app.data_dir) / "app.log.jsonl")
    for fn in (write, read_tail, clear, log_path):
        api.bind(fn)
