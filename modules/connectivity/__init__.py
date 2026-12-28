"""`connectivity` modülü: masaüstü + mobil ağ durumu ve erişilebilirlik kontrolü (sıfır dış bağımlılık)."""
from __future__ import annotations

import os
import socket
import sys
import time
from typing import Any

__version__ = "1.0.0"


def _effective_platform() -> str:
    drv = os.environ.get("FW_DRIVER", "").lower()
    if drv in ("android", "ios"):
        return drv
    if "ANDROID_ROOT" in os.environ or "ANDROID_DATA" in os.environ:
        return "android"
    return {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")


def local_ip() -> str:
    """Cihazın yerel ağ IP adresini döndürür (ağ yoksa 127.0.0.1)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.settimeout(0.5)
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def can_reach(host: str, port: int = 443, timeout: float = 2.0) -> dict[str, Any]:
    """Belirtilen host:port hedefine TCP bağlantısı kurup gecikmeyi ölçer."""
    t0 = time.perf_counter()
    try:
        with socket.create_connection((str(host), int(port)), timeout=float(timeout)):
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {"reachable": True, "host": host, "port": int(port), "latency_ms": ms}
    except Exception as exc:
        return {"reachable": False, "host": host, "port": int(port), "latency_ms": None, "error": str(exc)}


def status(host: str = "1.1.1.1", port: int = 53, timeout: float = 1.5) -> dict[str, Any]:
    """Çevrimiçi durumu, yerel IP ve temel gecikme bilgisini döndürür."""
    res = can_reach(host, port, timeout)
    return {
        "online": bool(res["reachable"]),
        "local_ip": local_ip(),
        "latency_ms": res["latency_ms"],
        "platform": _effective_platform(),
    }


def register(api) -> None:
    for fn in (status, can_reach, local_ip):
        api.bind(fn)
