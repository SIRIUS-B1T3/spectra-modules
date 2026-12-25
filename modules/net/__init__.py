"""`net` modülü: port kontrolü, boş port bulma, DNS, yerel IP ve SHA-256 doğrulamalı dosya indirme."""
from __future__ import annotations

import hashlib
import socket
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

__version__ = "1.0.0"
_MAX_DOWNLOAD_BYTES = 128 * 1024 * 1024


def free_port(host: str = "127.0.0.1") -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return int(s.getsockname()[1])


def port_check(host: str, port: int, timeout: float = 1.5) -> bool:
    try:
        with socket.create_connection((host, int(port)), timeout=max(0.1, min(float(timeout), 30.0))):
            return True
    except OSError:
        return False


def dns_lookup(hostname: str) -> list[str]:
    infos = socket.getaddrinfo(hostname, None)
    return sorted({info[4][0] for info in infos})


def local_ip() -> str:
    try:
        return socket.gethostbyname(socket.gethostname())
    except OSError:
        return "127.0.0.1"


def download(url: str, dest: str, sha256: str | None = None, timeout: float = 30.0, max_bytes: int = _MAX_DOWNLOAD_BYTES) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"yalnız http/https desteklenir: {url!r}")
    out = Path(dest).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".part")
    h = hashlib.sha256()
    total = 0
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "spectra-net/1.0"})
        with urllib.request.urlopen(req, timeout=max(1.0, min(float(timeout), 300.0))) as resp, tmp.open("wb") as fh:
            for chunk in iter(lambda: resp.read(1 << 16), b""):
                total += len(chunk)
                if total > max_bytes:
                    raise ValueError(f"indirme boyutu sınırı aşıldı (> {max_bytes} bayt)")
                h.update(chunk)
                fh.write(chunk)
        digest = h.hexdigest()
        if sha256 is not None and digest != sha256.lower().strip():
            raise ValueError(f"SHA-256 uyuşmazlığı: beklenen={sha256}, hesaplanan={digest}")
        tmp.replace(out)
        return {"path": str(out), "bytes": total, "sha256": digest}
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def register(api) -> None:
    for fn in (free_port, port_check, dns_lookup, local_ip, download):
        api.bind(fn)
