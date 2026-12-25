"""`sysinfo` modülü: OS, CPU, bellek ve disk kullanımı bilgileri (sıfır dış bağımlılık)."""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

__version__ = "1.0.0"


def os_info() -> dict[str, Any]:
    return {
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "platform": sys.platform,
    }


def cpu_count() -> int:
    return int(os.cpu_count() or 1)


def disk_usage(path: str = ".") -> dict[str, int]:
    du = shutil.disk_usage(Path(path).expanduser().resolve())
    return {"total": du.total, "used": du.used, "free": du.free}


def memory_info() -> dict[str, int | None]:
    total: int | None = None
    available: int | None = None
    try:
        if sys.platform.startswith("linux"):
            for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
                if line.startswith("MemTotal:"):
                    total = int(line.split()[1]) * 1024
                elif line.startswith("MemAvailable:"):
                    available = int(line.split()[1]) * 1024
        elif sys.platform == "win32":
            import ctypes

            class _MS(ctypes.Structure):
                _fields_ = [
                    ("len", ctypes.c_ulong), ("load", ctypes.c_ulong),
                    ("total", ctypes.c_ulonglong), ("avail", ctypes.c_ulonglong),
                    ("tp", ctypes.c_ulonglong), ("ap", ctypes.c_ulonglong),
                    ("tv", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong), ("x", ctypes.c_ulonglong),
                ]
            m = _MS(); m.len = ctypes.sizeof(_MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            total, available = int(m.total), int(m.avail)
        elif sys.platform == "darwin":
            r = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=5)
            if r.returncode == 0 and r.stdout.strip().isdigit():
                total = int(r.stdout.strip())
    except Exception:
        pass
    return {"total": total, "available": available}


def register(api) -> None:
    for fn in (os_info, cpu_count, disk_usage, memory_info):
        api.bind(fn)
