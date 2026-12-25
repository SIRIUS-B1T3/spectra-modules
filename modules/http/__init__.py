"""`http` modülü: yalnız http/https şemalarına izin veren, boyut/süre sınırlı stdlib HTTP istemcisi."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Optional

__version__ = "1.0.0"
ALLOWED_SCHEMES = frozenset({"http", "https"})
MAX_BYTES = 16 * 1024 * 1024


def _validate_url(url: str) -> str:
    scheme = urllib.parse.urlparse(url).scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise ValueError(f"yalnız http ve https adreslerine izin verilir (verilen: {scheme!r})")
    return url


def request(
    url: str,
    method: str = "GET",
    headers: Optional[dict[str, str]] = None,
    body: Optional[str] = None,
    timeout: float = 20.0,
) -> dict[str, Any]:
    _validate_url(url)
    hdrs = {"User-Agent": "spectra-http/1.0", **(headers or {})}
    data = body.encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError(f"yanıt boyut sınırı aşıldı (> {MAX_BYTES} bayt)")
            return {
                "status": resp.status,
                "headers": dict(resp.headers.items()),
                "text": raw.decode("utf-8", errors="replace"),
            }
    except urllib.error.HTTPError as exc:
        err_body = exc.read(65536).decode("utf-8", errors="replace")
        return {"status": exc.code, "headers": dict(exc.headers.items()), "text": err_body}


def get(url: str, headers: Optional[dict[str, str]] = None, timeout: float = 20.0) -> dict[str, Any]:
    return request(url, method="GET", headers=headers, timeout=timeout)


def post_json(url: str, payload: Any, headers: Optional[dict[str, str]] = None, timeout: float = 20.0) -> dict[str, Any]:
    hdrs = {"Content-Type": "application/json", **(headers or {})}
    return request(url, method="POST", headers=hdrs, body=json.dumps(payload, ensure_ascii=False), timeout=timeout)


def register(api) -> None:
    for fn in (request, get, post_json):
        api.bind(fn)
