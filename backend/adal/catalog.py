"""Каталог ЖК, заявки на добавление ЖК и ссылки застройщиков.

- data/requests.jsonl — заявки «Запросить добавление ЖК»: только название, адрес, застройщик и комментарий,
  без персональных данных (телефоны, e-mail, ИИН и ссылки вырезаются, текст объявления не сохраняется);
- data/registry_added.csv — ЖК, добавленные специалистом по заявке (статусы unknown, обязателен source_ref с датой обращения);
- data/developer_links.csv — видео и сайт застройщика (complex_id, type, url, source). Строки «ПРИМЕР…» не загружаются.
"""

from __future__ import annotations

import csv
import json
import re
import uuid
from datetime import datetime
from pathlib import Path

LINK_COLUMNS = ["complex_id", "type", "url", "source"]
ADDED_COLUMNS = ["complex_id", "name_variants", "address", "land_plot", "building", "developer", "developer_bin",
                 "construction_status", "basis_status", "valid_from", "valid_to", "source_ref", "document_ref", "notes"]

_PII = [
    (re.compile(r"(?:\+?7|8)[\s\-()]*\d{3}[\s\-()]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}"), "<телефон>"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "<e-mail>"),
    (re.compile(r"\b\d{12}\b"), "<номер>"),  # ИИН/БИН не храним в заявке
    (re.compile(r"https?://\S+"), "<ссылка>"),
]


def scrub(s: str | None, limit: int = 200) -> str:
    s = (s or "").strip()[:limit * 2]
    for rx, repl in _PII:
        s = rx.sub(repl, s)
    return re.sub(r"\s+", " ", s).strip()[:limit]


def load_links(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = [{k: (r.get(k) or "").strip() for k in LINK_COLUMNS} for r in csv.DictReader(f)]
    return [r for r in rows if r["complex_id"] and r["url"].startswith(("http://", "https://"))
            and not r["complex_id"].upper().startswith("ПРИМЕР")]


class Requests:
    def __init__(self, data: Path):
        self.path = Path(data) / "requests.jsonl"
        self.added = Path(data) / "registry_added.csv"

    def all(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(x) for x in self.path.read_text(encoding="utf-8").splitlines() if x.strip()]

    def _write(self, rows: list[dict]) -> None:
        with self.path.open("w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    def create(self, name: str, address: str = "", developer: str = "", comment: str = "", source: str = "web") -> dict:
        row = {"id": uuid.uuid4().hex[:10], "ts": datetime.now().isoformat(timespec="seconds"),
               "name": scrub(name, 120), "address": scrub(address), "developer": scrub(developer, 120),
               "comment": scrub(comment, 300), "source": scrub(source, 40), "status": "new", "complex_id": None}
        with self.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row

    def add_to_registry(self, req_id: str, name: str, developer: str, address: str, source_url: str, accessed: str) -> dict:
        rows = self.all()
        req = next((r for r in rows if r["id"] == req_id), None)
        if not req:
            raise KeyError(req_id)
        if req["status"] == "added":
            raise ValueError("заявка уже обработана")
        slug = re.sub(r"[^A-Z0-9]+", "-", name.upper().encode("ascii", "ignore").decode()).strip("-")[:20] or "ZK"
        cid = f"AKT-ADD-{slug}-{req_id[:4].upper()}"
        new = not self.added.exists()
        with self.added.open("a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=ADDED_COLUMNS)
            if new:
                w.writeheader()
            w.writerow({"complex_id": cid, "name_variants": name.strip(), "address": address.strip(), "land_plot": "",
                        "building": "корпус не указан в источнике", "developer": developer.strip(), "developer_bin": "",
                        "construction_status": "unknown", "basis_status": "unknown", "valid_from": accessed, "valid_to": "",
                        "source_ref": f"{source_url.strip()} (обращение {accessed})", "document_ref": f"request:{req_id}",
                        "notes": "добавлено специалистом по заявке; статусы не проверены (unknown)"})
        req.update(status="added", complex_id=cid, added_at=datetime.now().isoformat(timespec="seconds"))
        self._write(rows)
        return req
