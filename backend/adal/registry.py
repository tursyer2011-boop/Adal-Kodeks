"""Реестр корпусов (registry*.csv) и рыночные медианы (market_prices*.csv)."""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

from .normalize import Building, building_of, mkr_of, house_of, name_key


@dataclass
class Record:
    complex_id: str
    developer: str
    developer_bin: str
    construction_status: str
    basis_status: str
    valid_from: str
    valid_to: str
    source_ref: str
    document_ref: str
    raw: dict

    def valid_on(self, d: str) -> bool:
        return (not self.valid_from or self.valid_from <= d) and (not self.valid_to or d < self.valid_to)


@dataclass
class Complex:
    """Объект проверки (один complex_id) и все его записи во времени."""

    complex_id: str
    names: list[str]
    name_keys: list[str]
    building: Building | None
    mkr: str | None
    house: str | None
    developer: str
    developer_bin: str
    synthetic: bool
    records: list[Record] = field(default_factory=list)

    @property
    def display_name(self) -> str:
        return self.names[0] if self.names else self.complex_id

    def record_at(self, d: str) -> Record | None:
        """Запись, действующая на дату (valid_from <= d < valid_to). Нет записи -> None (статусы unknown).
        Если действуют несколько записей (например, автообновление из официального источника), берётся самая поздняя."""
        valid = [r for r in self.records if r.valid_on(d)]
        return valid[-1] if valid else None


class Registry:
    def __init__(self, complexes: dict[str, Complex]):
        self.complexes = complexes

    @classmethod
    def load(cls, paths: list[Path | str]) -> "Registry":
        cx: dict[str, Complex] = {}
        for p in paths:
            with Path(p).open(encoding="utf-8", newline="") as f:
                for row in csv.DictReader(f):
                    rec = Record(
                        complex_id=row["complex_id"],
                        developer=row.get("developer", ""),
                        developer_bin=row.get("developer_bin", ""),
                        construction_status=row.get("construction_status") or "unknown",
                        basis_status=row.get("basis_status") or "unknown",
                        valid_from=row.get("valid_from", ""),
                        valid_to=row.get("valid_to", ""),
                        source_ref=row.get("source_ref", ""),
                        document_ref=row.get("document_ref", ""),
                        raw=row,
                    )
                    c = cx.get(rec.complex_id)
                    if c is None:
                        names = [n.strip() for n in row.get("name_variants", "").split("|") if n.strip()]
                        b_text = row.get("building", "")
                        addr = " ".join([row.get("address", ""), row.get("land_plot", "")])
                        c = Complex(
                            complex_id=rec.complex_id,
                            names=names,
                            name_keys=sorted({k for k in (name_key(n) for n in names) if k}, key=len, reverse=True),
                            building=None if "не указан" in b_text else building_of(b_text),
                            mkr=mkr_of(addr),
                            house=house_of(addr),
                            developer=rec.developer,
                            developer_bin=rec.developer_bin,
                            synthetic=rec.document_ref == "synthetic" or rec.complex_id.startswith(("SYN-", "DEMO-")),
                        )
                        cx[rec.complex_id] = c
                    c.records.append(rec)
                    if rec.developer and not c.developer:
                        c.developer = rec.developer
        for c in cx.values():
            c.records.sort(key=lambda r: r.valid_from or "")
        return cls(cx)

    def __iter__(self):
        return iter(self.complexes.values())

    def get(self, cid: str) -> Complex | None:
        return self.complexes.get(cid)


class Prices:
    def __init__(self, rows: dict[tuple[str, str], int]):
        self.rows = rows

    @classmethod
    def load(cls, paths: list[Path | str]) -> "Prices":
        rows: dict[tuple[str, str], int] = {}
        for p in paths:
            with Path(p).open(encoding="utf-8", newline="") as f:
                for r in csv.DictReader(f):
                    try:
                        rows[(r["district_id"], r["month"])] = int(float(r["median_kzt_m2"]))
                    except (KeyError, ValueError):
                        continue
        return cls(rows)

    def median(self, district_id: str | None, month: str) -> int | None:
        """Медиана для месяца объявления (в файле уже посчитана за 12 полных месяцев до него)."""
        if not district_id:
            return None
        return self.rows.get((district_id, month))
