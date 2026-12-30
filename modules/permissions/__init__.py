"""`permissions` modülü: masaüstü çalışma zamanı izin sorgulama (sıfır dış bağımlılık)."""
from __future__ import annotations

import sys
from typing import Any

__version__ = "1.2.0"

_SUPPORTED = ("camera", "microphone", "location", "storage", "notifications")


def _desktop_platform() -> str:
    return {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")


def supported() -> list[str]:
    return list(_SUPPORTED)


def check(name: str) -> dict[str, Any]:
    perm = str(name or "").strip().lower()
    if perm not in _SUPPORTED:
        raise ValueError(f"Desteklenmeyen izin adı: {perm!r} (desteklenenler: {', '.join(_SUPPORTED)})")
    plat = _desktop_platform()
    desktop_status = "granted" if perm in ("storage", "notifications") else "unknown"
    return {"permission": perm, "status": desktop_status, "platform": plat}


def check_all() -> dict[str, str]:
    return {p: check(p)["status"] for p in _SUPPORTED}


def register(api) -> None:
    for fn in (supported, check, check_all):
        api.bind(fn)
