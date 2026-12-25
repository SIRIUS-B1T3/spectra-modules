"""`csv_tools` modülü: UTF-8/BOM (Excel uyumlu) CSV/TSV okuma, yazma ve JSON dönüştürme."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

__version__ = "1.0.0"


def read(path: str, delimiter: str = ",", limit: int = 50_000) -> list[dict[str, str]]:
    p = Path(path).expanduser().resolve()
    rows: list[dict[str, str]] = []
    with p.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh, delimiter=delimiter)
        for i, row in enumerate(reader):
            if i >= limit:
                break
            rows.append(dict(row))
    return rows


def write(path: str, rows: list[dict[str, Any]], delimiter: str = ",", bom: bool = False) -> dict[str, Any]:
    p = Path(path).expanduser().resolve()
    p.parent.mkdir(parents=True, exist_ok=True)
    fields: list[str] = []
    for r in rows:
        for k in r.keys():
            if k not in fields:
                fields.append(k)
    enc = "utf-8-sig" if bom else "utf-8"
    with p.open("w", encoding=enc, newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, delimiter=delimiter)
        if fields:
            writer.writeheader()
            writer.writerows(rows)
    return {"path": str(p), "rows": len(rows), "columns": fields}


def to_json(csv_path: str, json_path: str, delimiter: str = ",") -> dict[str, Any]:
    rows = read(csv_path, delimiter=delimiter)
    out = Path(json_path).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"path": str(out), "rows": len(rows)}


def from_json(json_path: str, csv_path: str, delimiter: str = ",", bom: bool = False) -> dict[str, Any]:
    data = json.loads(Path(json_path).expanduser().resolve().read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("JSON kök öğesi bir liste olmalıdır")
    return write(csv_path, [r for r in data if isinstance(r, dict)], delimiter=delimiter, bom=bom)


def register(api) -> None:
    for fn in (read, write, to_json, from_json):
        api.bind(fn)
