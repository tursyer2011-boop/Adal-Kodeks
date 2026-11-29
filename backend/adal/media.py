"""Упоминания в СМИ: data/media_mentions.csv. Только «в СМИ сообщалось, не доказано» — статусы не меняют.

Колонки: complex_id, outlet, title, url, date, quote, comment.
Строки, где complex_id начинается с «ПРИМЕР», — образец заполнения, не загружаются.
"""

from __future__ import annotations

import csv
from pathlib import Path

COLUMNS = ["complex_id", "outlet", "title", "url", "date", "quote", "comment"]


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = [{k: (r.get(k) or "").strip() for k in COLUMNS} for r in csv.DictReader(f)]
    return [r for r in rows if r["complex_id"] and not r["complex_id"].upper().startswith("ПРИМЕР")]


def for_complex(rows: list[dict], complex_id: str | None) -> list[dict]:
    return [r for r in rows if complex_id and r["complex_id"] == complex_id]
