"""`permissions` modülü: masaüstü + mobil çalışma zamanı izin sorgulama (sıfır dış bağımlılık)."""
from __future__ import annotations

import os
import sys
from typing import Any

__version__ = "1.0.0"

_SUPPORTED = ("camera", "microphone", "location", "storage", "notifications")
_ANDROID_MAP = {
    "camera": "android.permission.CAMERA",
    "microphone": "android.permission.RECORD_AUDIO",
    "location": "android.permission.ACCESS_FINE_LOCATION",
    "storage": "android.permission.READ_EXTERNAL_STORAGE",
    "notifications": "android.permission.POST_NOTIFICATIONS",
}


def _effective_platform() -> str:
    drv = os.environ.get("FW_DRIVER", "").lower()
    if drv in ("android", "ios"):
        return drv
    if "ANDROID_ROOT" in os.environ or "ANDROID_DATA" in os.environ:
        return "android"
    return {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")


def supported() -> list[str]:
    return list(_SUPPORTED)


def check(name: str) -> dict[str, Any]:
    perm = str(name or "").strip().lower()
    if perm not in _SUPPORTED:
        raise ValueError(f"Desteklenmeyen izin adı: {perm!r} (desteklenenler: {', '.join(_SUPPORTED)})")
    plat = _effective_platform()
    if plat == "android":
        status = "prompt"
        try:
            from java import jclass  # type: ignore
            Python = jclass("com.chaquo.python.Python")
            ctx = Python.getPlatform().getApplication()
            pm_granted = 0
            res = ctx.checkSelfPermission(_ANDROID_MAP[perm])
            status = "granted" if res == pm_granted else "denied"
        except Exception:
            status = "prompt"
        return {"permission": perm, "status": status, "platform": plat}
    if plat == "ios":
        return {"permission": perm, "status": "prompt", "platform": plat}
    # Masaüstünde depolama ve bildirimler varsayılan olarak erişilebilir kabul edilir
    desktop_status = "granted" if perm in ("storage", "notifications") else "unknown"
    return {"permission": perm, "status": desktop_status, "platform": plat}


def check_all() -> dict[str, str]:
    return {p: check(p)["status"] for p in _SUPPORTED}


def register(api) -> None:
    for fn in (supported, check, check_all):
        api.bind(fn)
