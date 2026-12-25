"""`markdown` modülü: XSS korumalı saf Python Markdown -> HTML dönüştürücü, frontmatter ve TOC."""
from __future__ import annotations

import html
import re
from typing import Any

__version__ = "1.0.0"

_INLINE_CODE = re.compile(r"`([^`]+)`")
_BOLD = re.compile(r"\*\*([^*]+)\*\*")
_ITALIC = re.compile(r"(?<!\*)\*([^*]+)\*(?!\*)")
_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def _safe_url(url: str) -> str:
    u = url.strip()
    low = u.lower()
    if low.startswith(("http://", "https://", "mailto:", "#", "/")):
        return html.escape(u, quote=True)
    return "#"


def _inline(text: str) -> str:
    s = html.escape(text)
    s = _INLINE_CODE.sub(r"<code>\1</code>", s)
    s = _BOLD.sub(r"<strong>\1</strong>", s)
    s = _ITALIC.sub(r"<em>\1</em>", s)
    s = _LINK.sub(lambda m: f'<a href="{_safe_url(m.group(2))}">{m.group(1)}</a>', s)
    return s


def frontmatter(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    meta: dict[str, str] = {}
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                for ln in lines[1:i]:
                    if ":" in ln:
                        k, v = ln.split(":", 1)
                        meta[k.strip()] = v.strip().strip("'\"")
                return {"meta": meta, "body": "\n".join(lines[i + 1 :])}
    return {"meta": {}, "body": text}


def toc(text: str) -> list[dict[str, Any]]:
    body = frontmatter(text)["body"]
    out: list[dict[str, Any]] = []
    for ln in body.splitlines():
        m = re.match(r"^(#{1,6})\s+(.+)$", ln.strip())
        if m:
            title = m.group(2).strip()
            slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "section"
            out.append({"level": len(m.group(1)), "title": title, "slug": slug})
    return out


def render(text: str) -> str:
    body = frontmatter(text)["body"]
    lines = body.splitlines()
    out: list[str] = []
    in_code = False
    in_list = False
    for raw in lines:
        if raw.strip().startswith("```"):
            if in_list:
                out.append("</ul>"); in_list = False
            out.append("</code></pre>" if in_code else "<pre><code>")
            in_code = not in_code
            continue
        if in_code:
            out.append(html.escape(raw))
            continue
        stripped = raw.strip()
        if not stripped:
            if in_list:
                out.append("</ul>"); in_list = False
            continue
        hm = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if hm:
            if in_list:
                out.append("</ul>"); in_list = False
            lvl = len(hm.group(1))
            out.append(f"<h{lvl}>{_inline(hm.group(2))}</h{lvl}>")
            continue
        lm = re.match(r"^[-*]\s+(.+)$", stripped)
        if lm:
            if not in_list:
                out.append("<ul>"); in_list = True
            out.append(f"<li>{_inline(lm.group(1))}</li>")
            continue
        if in_list:
            out.append("</ul>"); in_list = False
        out.append(f"<p>{_inline(stripped)}</p>")
    if in_list:
        out.append("</ul>")
    if in_code:
        out.append("</code></pre>")
    return "\n".join(out)


def strip(text: str) -> str:
    body = frontmatter(text)["body"]
    s = re.sub(r"```.*?```", "", body, flags=re.DOTALL)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"^#{1,6}\s+", "", s, flags=re.MULTILINE)
    s = re.sub(r"[*_~]", "", s)
    return s.strip()


def register(api) -> None:
    for fn in (render, strip, frontmatter, toc):
        api.bind(fn)
