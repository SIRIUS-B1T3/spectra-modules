"""`permissions` modülü: masaüstü + mobil çalışma zamanı izin sorgulama (sıfır dış bağımlılık)."""
from __future__ import annotations

import os
import re
import sys
from typing import Any

__version__ = "1.1.0"

_ANDROID_MAP = {
    "camera": "android.permission.CAMERA",
    "microphone": "android.permission.RECORD_AUDIO",
    "location": "android.permission.ACCESS_FINE_LOCATION",
    "storage": "android.permission.READ_EXTERNAL_STORAGE",
    "notifications": "android.permission.POST_NOTIFICATIONS",
    "biometric": "android.permission.USE_BIOMETRIC",
    "bluetooth": "android.permission.BLUETOOTH_CONNECT",
    "nfc": "android.permission.NFC",
    "vibrate": "android.permission.VIBRATE",
}
_SUPPORTED = tuple(_ANDROID_MAP.keys())
_RAW_ANDROID_RE = re.compile(r"^[A-Za-z0-9_.]+\.permission\.[A-Z0-9_]+$")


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
    """Kısa izin adını (örn. 'camera', 'biometric') veya ham Android izin dizesini
    (örn. 'android.permission.USE_BIOMETRIC') sorgular."""
    raw = str(name or "").strip()
    low = raw.lower()
    if low in _ANDROID_MAP:
        perm_key = low
        android_perm = _ANDROID_MAP[low]
    elif _RAW_ANDROID_RE.match(raw):
        perm_key = raw
        android_perm = raw
    else:
        raise ValueError(
            f"Desteklenmeyen izin adı: {raw!r} "
            f"(desteklenen kısa adlar: {', '.join(_SUPPORTED)} veya 'android.permission.<AD>')"
        )
    plat = _effective_platform()
    if plat == "android":
        status = "prompt"
        try:
            from java import jclass  # type: ignore
            Python = jclass("com.chaquo.python.Python")
            ctx = Python.getPlatform().getApplication()
            res = ctx.checkSelfPermission(android_perm)
            status = "granted" if res == 0 else "denied"
        except Exception:
            status = "prompt"
        return {"permission": perm_key, "android_permission": android_perm, "status": status, "platform": plat}
    if plat == "ios":
        return {"permission": perm_key, "status": "prompt", "platform": plat}
    desktop_status = "granted" if perm_key in ("storage", "notifications") else "unknown"
    return {"permission": perm_key, "status": desktop_status, "platform": plat}


def check_all() -> dict[str, str]:
    return {p: check(p)["status"] for p in _SUPPORTED}


def register(api) -> None:
    for fn in (supported, check, check_all):
        api.bind(fn)
