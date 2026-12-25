"""`archive` modülü: zip-slip korumalı güvenli ZIP ve TAR.GZ işlemleri."""
from __future__ import annotations

import tarfile
import zipfile
from pathlib import Path
from typing import Any

__version__ = "1.0.0"


def _safe_dest(dest_root: Path, member_name: str) -> Path:
    if member_name.startswith(("/", "\\")) or ".." in Path(member_name).parts:
        raise ValueError(f"güvensiz arşiv yolu reddedildi: {member_name!r}")
    target = (dest_root / member_name).resolve()
    root_res = dest_root.resolve()
    if target != root_res and root_res not in target.parents:
        raise ValueError(f"arşiv hedef dışına çıkıyor: {member_name!r}")
    return target


def create(source: str, output: str, fmt: str = "zip") -> dict[str, Any]:
    src = Path(source).expanduser().resolve()
    out = Path(output).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if not src.exists():
        raise FileNotFoundError(str(src))
    items = [(p, p.relative_to(src).as_posix()) for p in sorted(src.rglob("*")) if p.is_file()] if src.is_dir() else [(src, src.name)]
    if fmt == "zip":
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
            for p, arc in items:
                zf.write(p, arc)
    elif fmt in ("tar.gz", "tgz"):
        with tarfile.open(out, "w:gz") as tf:
            for p, arc in items:
                tf.add(p, arcname=arc, recursive=False)
    else:
        raise ValueError(f"desteklenmeyen arşiv biçimi: {fmt}")
    return {"path": str(out), "files": len(items), "bytes": out.stat().st_size}


def list_entries(archive_path: str) -> list[dict[str, Any]]:
    p = Path(archive_path).expanduser().resolve()
    if zipfile.is_zipfile(p):
        with zipfile.ZipFile(p, "r") as zf:
            return [{"name": i.filename, "size": i.file_size, "is_dir": i.is_dir()} for i in zf.infolist()]
    with tarfile.open(p, "r:*") as tf:
        return [{"name": m.name, "size": m.size, "is_dir": m.isdir()} for m in tf.getmembers()]


def extract(archive_path: str, dest: str) -> dict[str, Any]:
    p = Path(archive_path).expanduser().resolve()
    out = Path(dest).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    count = 0
    if zipfile.is_zipfile(p):
        with zipfile.ZipFile(p, "r") as zf:
            for info in zf.infolist():
                target = _safe_dest(out, info.filename)
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info, "r") as src_f, target.open("wb") as dst_f:
                        dst_f.write(src_f.read())
                    count += 1
    else:
        with tarfile.open(p, "r:*") as tf:
            for m in tf.getmembers():
                if m.issym() or m.islnk():
                    raise ValueError(f"arşivde sembolik/sabit bağlantı reddedildi: {m.name!r}")
                target = _safe_dest(out, m.name)
                if m.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                elif m.isfile():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    fobj = tf.extractfile(m)
                    if fobj is not None:
                        target.write_bytes(fobj.read())
                        count += 1
    return {"dest": str(out), "files": count}


def register(api) -> None:
    for fn in (create, list_entries, extract):
        api.bind(fn)
