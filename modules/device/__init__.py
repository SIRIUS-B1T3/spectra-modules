"""`device` modülü: çapraz platform (masaüstü + mobil) cihaz ve pil bilgisi (sıfır dış bağımlılık)."""
from __future__ import annotations

import locale
import os
import platform
import sys
import time
from pathlib import Path
from typing import Any

__version__ = "1.0.0"


def _effective_platform() -> str:
    drv = os.environ.get("FW_DRIVER", "").lower()
    if drv in ("android", "ios"):
        return drv
    if "ANDROID_ROOT" in os.environ or "ANDROID_DATA" in os.environ:
        return "android"
    return {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")


def info() -> dict[str, Any]:
    plat = _effective_platform()
    return {
        "platform": plat,
        "is_mobile": plat in ("android", "ios"),
        "is_desktop": plat in ("linux", "windows", "macos"),
        "arch": platform.machine(),
        "python": platform.python_version(),
        "locale": (locale.getlocale()[0] or ""),
        "timezone": time.tzname[0] if time.tzname else "",
    }


def battery() -> dict[str, Any]:
    """Pil yüzdesi ve şarj durumu (desteklenmiyorsa None döner)."""
    try:
        if sys.platform.startswith("linux"):
            ps = Path("/sys/class/power_supply")
            if ps.is_dir():
                for bat in sorted(ps.glob("BAT*")):
                    cap = bat / "capacity"
                    st = bat / "status"
                    if cap.is_file():
                        pct = int(cap.read_text(encoding="utf-8").strip())
                        status = st.read_text(encoding="utf-8").strip() if st.is_file() else ""
                        return {"percent": pct, "charging": status.lower() == "charging", "status": status}
        elif sys.platform == "win32":
            import ctypes

            class _SPS(ctypes.Structure):
                _fields_ = [("ACLineStatus", ctypes.c_byte), ("BatteryFlag", ctypes.c_byte),
                            ("BatteryLifePercent", ctypes.c_byte), ("SystemStatusFlag", ctypes.c_byte),
                            ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]
            s = _SPS()
            if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s)):
                pct = None if s.BatteryLifePercent == 255 else int(s.BatteryLifePercent)
                return {"percent": pct, "charging": s.ACLineStatus == 1, "status": "AC" if s.ACLineStatus == 1 else "Battery"}
    except Exception:
        pass
    return {"percent": None, "charging": None, "status": "unknown"}


def register(api) -> None:
    for fn in (info, battery):
        api.bind(fn)
