"""`fs` modülü: güvenli dosya sistemi yardımcıları (metin okuma/yazma, listeleme, stat, mkdir, remove)."""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

__version__ = "1.0.0"
_BASE_DIR: Path | None = None
_MAX_READ_BYTES = 16 * 1024 * 1024


def _resolve(path: str) -> Path:
    p = Path(path).expanduser()
    if not p.is_absolute() and _BASE_DIR is not None:
        p = _BASE_DIR / p
    return p.resolve()


def exists(path: str) -> bool:
    return _resolve(path).exists()


def stat(path: str) -> dict[str, Any]:
    p = _resolve(path)
    st = p.stat()
    return {
        "path": str(p),
        "is_file": p.is_file(),
        "is_dir": p.is_dir(),
        "size": st.st_size,
        "mtime": st.st_mtime,
    }


def read_text(path: str, encoding: str = "utf-8") -> str:
    p = _resolve(path)
    if p.stat().st_size > _MAX_READ_BYTES:
        raise ValueError(f"dosya çok büyük (> {_MAX_READ_BYTES} bayt): {p}")
    return p.read_text(encoding=encoding)


def write_text(path: str, content: str, encoding: str = "utf-8") -> dict[str, Any]:
    p = _resolve(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".fs-", suffix=".tmp", dir=str(p.parent))
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding=encoding) as fh:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, p)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    return {"path": str(p), "bytes": p.stat().st_size}


def list_dir(path: str = ".") -> list[dict[str, Any]]:
    p = _resolve(path)
    if not p.is_dir():
        raise NotADirectoryError(str(p))
    out: list[dict[str, Any]] = []
    for child in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
        out.append({
            "name": child.name,
            "path": str(child),
            "is_dir": child.is_dir(),
            "size": child.stat().st_size if child.is_file() else 0,
        })
    return out


def mkdir(path: str) -> str:
    p = _resolve(path)
    p.mkdir(parents=True, exist_ok=True)
    return str(p)


def remove(path: str, recursive: bool = False) -> bool:
    p = _resolve(path)
    if not p.exists():
        return False
    if p.is_dir():
        if not recursive:
            p.rmdir()
        else:
            shutil.rmtree(p)
    else:
        p.unlink()
    return True


def register(api) -> None:
    global _BASE_DIR
    _BASE_DIR = Path(api.app.data_dir)
    for fn in (exists, stat, read_text, write_text, list_dir, mkdir, remove):
        api.bind(fn)
