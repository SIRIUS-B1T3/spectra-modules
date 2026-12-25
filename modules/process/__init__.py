"""`process` modülü: izin listesi (allowlist) ve Windows CREATE_NO_WINDOW destekli güvenli alt süreç yardımcıları."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

__version__ = "1.0.0"
_NO_WIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_ALLOWLIST: set[str] | None = None
_MAX_OUTPUT = 1 << 20


def set_allowlist(commands: list[str] | None) -> None:
    """İzin verilen komut adlarını belirler (`None` = kısıtlama yok, boş liste = tümü engelli)."""
    global _ALLOWLIST
    _ALLOWLIST = None if commands is None else {Path(c).name.lower() for c in commands}


def which(program: str) -> str | None:
    return shutil.which(program)


def run(cmd: list[str], cwd: str | None = None, timeout: float = 30.0) -> dict[str, Any]:
    if not isinstance(cmd, list) or not cmd or not all(isinstance(x, str) for x in cmd):
        raise ValueError("cmd boş olmayan string listesi olmalıdır")
    exe_name = Path(cmd[0]).name.lower()
    if _ALLOWLIST is not None and exe_name not in _ALLOWLIST:
        raise PermissionError(f"komut izin listesinde değil: {cmd[0]!r}")
    r = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=max(0.5, min(float(timeout), 300.0)),
        creationflags=_NO_WIN,
    )
    return {
        "returncode": r.returncode,
        "stdout": r.stdout[:_MAX_OUTPUT],
        "stderr": r.stderr[:_MAX_OUTPUT],
    }


def env_get(name: str, default: str | None = None) -> str | None:
    return os.environ.get(name, default)


def register(api) -> None:
    for fn in (which, run, env_get):
        api.bind(fn)
