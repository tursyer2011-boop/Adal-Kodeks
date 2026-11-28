"""Проверка данных Adal Kodeks (ТЗ, разделы 5 и 6). Только стандартная библиотека.

Проверяет:
  1. listings_*.jsonl, labels_*.jsonl, registry*.csv, market_prices*.csv — по JSON-схемам из data/schemas/;
     predictions — по prediction.schema.json (если передан --predictions);
  2. уникальность listing_id и соответствие labels ↔ listings;
  3. каждая evidence.quote — точная подстрока текста объявления (ТЗ 5.3);
  4. периоды записей реестра одного complex_id не пересекаются (valid_from ≤ date < valid_to);
  5. у confirmed_absent заполнен source_ref (ТЗ 5.1);
  6. complex_id в разметке/evidence существует в реестре.

Запуск:  py -3.12 data/scripts/validate_data.py            (проверить всё в data/)
         py -3.12 data/scripts/validate_data.py --predictions data/predictions_val.jsonl --listings data/listings_val.jsonl
Код выхода 1, если есть ошибки.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[1]
SCHEMAS = DATA / "schemas"


# ------------------------------------------------------------- мини-валидатор JSON Schema
# Поддерживает подмножество draft 2020-12, используемое в data/schemas: type, enum, const,
# required, properties, additionalProperties, items, uniqueItems, minLength, pattern,
# minimum, maximum, exclusiveMinimum, oneOf, $ref (#/$defs/...).

_TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}


def schema_errors(value, schema: dict, root: dict, path: str = "$") -> list[str]:
    if "$ref" in schema:
        name = schema["$ref"].split("/")[-1]
        return schema_errors(value, root["$defs"][name], root, path)
    errs: list[str] = []
    if "oneOf" in schema:
        ok = [s for s in schema["oneOf"] if not schema_errors(value, s, root, path)]
        if len(ok) != 1:
            errs.append(f"{path}: подходит {len(ok)} вариантов oneOf вместо 1")
        return errs
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_TYPES[t](value) for t in types):
            return [f"{path}: ожидался тип {types}, получено {type(value).__name__}"]
    if "const" in schema and value != schema["const"]:
        errs.append(f"{path}: ожидалось {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{path}: {value!r} не входит в {schema['enum']}")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            errs.append(f"{path}: пустая строка")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errs.append(f"{path}: {value!r} не соответствует {schema['pattern']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errs.append(f"{path}: {value} < {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errs.append(f"{path}: {value} > {schema['maximum']}")
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            errs.append(f"{path}: {value} <= {schema['exclusiveMinimum']}")
    if isinstance(value, dict):
        for k in schema.get("required", []):
            if k not in value:
                errs.append(f"{path}: нет обязательного поля {k!r}")
        props = schema.get("properties", {})
        extra = schema.get("additionalProperties", True)
        for k, v in value.items():
            if k in props:
                errs += schema_errors(v, props[k], root, f"{path}.{k}")
            elif extra is False:
                errs.append(f"{path}: лишнее поле {k!r}")
            elif isinstance(extra, dict):
                errs += schema_errors(v, extra, root, f"{path}.{k}")
    if isinstance(value, list):
        if schema.get("uniqueItems") and len({json.dumps(v, sort_keys=True) for v in value}) != len(value):
            errs.append(f"{path}: повторяющиеся элементы")
        if "items" in schema:
            for i, v in enumerate(value):
                errs += schema_errors(v, schema["items"], root, f"{path}[{i}]")
    return errs


def load_schema(name: str) -> dict:
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as e:
                    raise SystemExit(f"{path}:{n}: неверный JSON: {e}")
    return rows


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# ------------------------------------------------------------- проверки

class Report:
    def __init__(self):
        self.errors: list[str] = []
        self.info: list[str] = []

    def err(self, msg: str):
        self.errors.append(msg)

    def check_schema(self, rows: list[dict], schema_name: str, where: str, id_field: str):
        schema = load_schema(schema_name)
        for i, row in enumerate(rows):
            for e in schema_errors(row, schema, schema):
                self.err(f"{where} [{row.get(id_field, i)}] {e}")


def quote_errors(listings: dict[str, dict], records: list[dict], where: str) -> list[str]:
    errs = []
    for r in records:
        lst = listings.get(r["listing_id"])
        if lst is None:
            continue
        for e in r.get("evidence", []):
            q = e.get("quote")
            if q is not None and q not in lst["text"]:
                errs.append(f"{where} [{r['listing_id']}] цитата не является точной подстрокой текста: {q!r}")
    return errs


def registry_checks(rep: Report, rows: list[dict], where: str):
    by_id: dict[str, list[dict]] = {}
    for r in rows:
        by_id.setdefault(r["complex_id"], []).append(r)
        if r.get("basis_status") == "confirmed_absent" and not r.get("source_ref", "").strip():
            rep.err(f"{where} [{r['complex_id']}] confirmed_absent без source_ref")
        if r.get("valid_from") and r.get("valid_to") and r["valid_from"] >= r["valid_to"]:
            rep.err(f"{where} [{r['complex_id']}] valid_from >= valid_to")
    lo, hi = "0000-00-00", "9999-99-99"
    for cid, recs in by_id.items():
        spans = sorted(((r["valid_from"] or lo), (r["valid_to"] or hi)) for r in recs)
        for (a1, b1), (a2, b2) in zip(spans, spans[1:]):
            if a2 < b1:  # полуинтервалы [from, to)
                rep.err(f"{where} [{cid}] периоды пересекаются: [{a1}, {b1}) и [{a2}, {b2})")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=DATA)
    ap.add_argument("--predictions", type=Path, nargs="*", default=[])
    ap.add_argument("--listings", type=Path, nargs="*", default=[], help="объявления для проверки цитат в predictions")
    a = ap.parse_args(argv)
    d: Path = a.data
    rep = Report()

    # реестр
    registry: list[dict] = []
    for path in sorted(d.glob("registry*.csv")):
        rows = read_csv(path)
        rep.check_schema(rows, "registry_row.schema.json", path.name, "complex_id")
        registry_checks(rep, rows, path.name)
        registry += rows
        unknown = sum(r["basis_status"] == "unknown" for r in rows)
        rep.info.append(f"{path.name}: {len(rows)} строк, {len({r['complex_id'] for r in rows})} объектов, basis unknown: {unknown}")
    registry_checks(rep, registry, "registry (все файлы)")
    complex_ids = {r["complex_id"] for r in registry}

    # цены
    for path in sorted(d.glob("market_prices*.csv")):
        rows = read_csv(path)
        for r in rows:  # CSV → числа
            for k, cast in (("median_kzt_m2", float), ("n_obs", int)):
                try:
                    r[k] = cast(r[k])
                except (ValueError, TypeError):
                    pass
        rep.check_schema(rows, "market_price_row.schema.json", path.name, "district_id")
        keys = [(r["district_id"], r["month"]) for r in rows]
        if len(keys) != len(set(keys)):
            rep.err(f"{path.name}: повторяется пара district_id+month")
        rep.info.append(f"{path.name}: {len(rows)} строк")

    # объявления и разметка
    all_listings: dict[str, dict] = {}
    for path in sorted(d.glob("listings_*.jsonl")):
        rows = read_jsonl(path)
        rep.check_schema(rows, "listing.schema.json", path.name, "listing_id")
        for r in rows:
            if r["listing_id"] in all_listings:
                rep.err(f"{path.name} [{r['listing_id']}] listing_id повторяется")
            all_listings[r["listing_id"]] = r
        split = path.stem.removeprefix("listings_")
        lab_path = d / f"labels_{split}.jsonl"
        if not lab_path.exists():
            rep.info.append(f"{path.name}: {len(rows)} объявлений, разметки нет")
            continue
        labels = read_jsonl(lab_path)
        rep.check_schema(labels, "label.schema.json", lab_path.name, "listing_id")
        ids, lids = {r["listing_id"] for r in rows}, {r["listing_id"] for r in labels}
        for x in sorted(ids - lids):
            rep.err(f"{lab_path.name}: нет разметки для {x}")
        for x in sorted(lids - ids):
            rep.err(f"{lab_path.name}: разметка для несуществующего объявления {x}")
        rep.errors += quote_errors({r["listing_id"]: r for r in rows}, labels, lab_path.name)
        for lab in labels:
            refs = [lab.get("complex_id")] + [e.get("complex_id") for e in lab.get("evidence", [])]
            for cid in filter(None, refs):
                if cid not in complex_ids:
                    rep.err(f"{lab_path.name} [{lab['listing_id']}] complex_id {cid} нет в реестре")
            if lab["match_status"] != "matched" and lab.get("complex_id") is not None:
                rep.err(f"{lab_path.name} [{lab['listing_id']}] complex_id должен быть null при {lab['match_status']}")
        langs = [l["lang"] for l in labels]
        share_kk = sum(x != "ru" for x in langs) / max(len(langs), 1)
        rep.info.append(f"{path.name}: {len(rows)} объявлений, казахских/смешанных {share_kk:.0%}")

    # предсказания
    extra_listings = {r["listing_id"]: r for p in a.listings for r in read_jsonl(p)} or all_listings
    for path in a.predictions:
        preds = read_jsonl(path)
        rep.check_schema(preds, "prediction.schema.json", path.name, "listing_id")
        rep.errors += quote_errors(extra_listings, preds, path.name)
        missing = set(extra_listings) - {p["listing_id"] for p in preds} if a.listings else set()
        for x in sorted(missing):
            rep.err(f"{path.name}: нет предсказания для {x}")
        rep.info.append(f"{path.name}: {len(preds)} предсказаний")

    out = sys.stdout
    for line in rep.info:
        print("  " + line, file=out)
    if rep.errors:
        print(f"\nОШИБКИ ({len(rep.errors)}):", file=out)
        for e in rep.errors[:200]:
            print("  - " + e, file=out)
        return 1
    print("\nOK: ошибок нет", file=out)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
