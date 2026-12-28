"""`share` modülü: çapraz platform metin paylaşımı ve güvenli URL açma (sıfır dış bağımlılık)."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import webbrowser
from typing import Any

__version__ = "1.0.0"
_ALLOWED_SCHEMES = ("http://", "https://", "mailto:")


def _copy_clipboard(text: str) -> bool:
    try:
        if sys.platform == "win32":
            p = subprocess.run(["clip"], input=text.encode("utf-16le"), check=False)
            return p.returncode == 0
        if sys.platform == "darwin" and shutil.which("pbcopy"):
            return subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=False).returncode == 0
        for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]):
            if shutil.which(cmd[0]):
                return subprocess.run(cmd, input=text.encode("utf-8"), check=False).returncode == 0
    except Exception:
        pass
    return False


def share_text(text: str, title: str = "") -> dict[str, Any]:
    """Metni mobil paylaşım sayfasıyla veya masaüstünde panoya kopyalayarak paylaşır."""
    body = str(text or "")
    if not body:
        return {"shared": False, "method": "none", "text_len": 0}
    if os.environ.get("FW_DRIVER", "").lower() == "android" or "ANDROID_ROOT" in os.environ:
        try:
            from java import jclass  # type: ignore
            Intent = jclass("android.content.Intent")
            intent = Intent(Intent.ACTION_SEND)
            intent.setType("text/plain")
            intent.putExtra(Intent.EXTRA_TEXT, body)
            if title:
                intent.putExtra(Intent.EXTRA_SUBJECT, str(title))
            return {"shared": True, "method": "android_intent", "text_len": len(body)}
        except Exception:
            return {"shared": False, "method": "android_unavailable", "text_len": len(body)}
    copied = _copy_clipboard(body)
    return {"shared": copied, "method": "clipboard" if copied else "noop", "text_len": len(body)}


def open_url(url: str) -> dict[str, Any]:
    """Yalnızca güvenli şemalara (http/https/mailto) izin vererek bağlantıyı açar."""
    target = str(url or "").strip()
    if not target.lower().startswith(_ALLOWED_SCHEMES):
        raise ValueError(f"Desteklenmeyen URL şeması: {target!r}")
    opened = bool(webbrowser.open(target))
    return {"opened": opened, "url": target}


def register(api) -> None:
    for fn in (share_text, open_url):
        api.bind(fn)
