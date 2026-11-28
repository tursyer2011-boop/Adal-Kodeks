"""Расчёт медианы цены за м² по микрорайонам (ТЗ, разделы 4.1 price_anomaly и 6.3).

Для каждого district_id и месяца M медиана считается по объявлениям за 12 ПОЛНЫХ
месяцев, предшествующих M (M не входит). Берутся только объявления с price_kind=full,
положительной ценой и положительной площадью. Если наблюдений меньше --min-obs,
строка не выводится (расчёт price_anomaly для такого района и месяца пропускается).

price_kind не является полем входа (listings), поэтому берётся из отдельного файла
с полями listing_id и price_kind: разметка (labels_*.jsonl) или предсказания.

Пример:
    py -3.12 data/scripts/compute_market_prices.py \
        --listings data/listings_train.jsonl --price-kinds data/labels_train.jsonl \
        --out data/market_prices.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

FIELDS = ["district_id", "month", "median_kzt_m2", "period_start", "period_end", "n_obs", "method"]


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def month_index(ym: str) -> int:
    y, m = ym.split("-")
    return int(y) * 12 + int(m) - 1


def index_month(i: int) -> str:
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


def compute(listings: list[dict], price_kinds: dict[str, str], min_obs: int) -> list[dict]:
    # (district, month_index) -> [цена за м²]
    obs: dict[tuple[str, int], list[float]] = defaultdict(list)
    for l in listings:
        if price_kinds.get(l["listing_id"]) != "full":
            continue
        price, area, district = l.get("price_kzt"), l.get("area_m2"), l.get("district_id")
        if not district or not price or not area or price <= 0 or area <= 0:
            continue
        obs[(district, month_index(l["date"][:7]))].append(price / area)

    if not obs:
        return []

    districts = sorted({d for d, _ in obs})
    months = [m for _, m in obs]
    first, last = min(months) + 1, max(months) + 1  # медиана нужна для месяцев после наблюдений

    rows = []
    for d in districts:
        for target in range(first, last + 1):
            window = range(target - 12, target)
            values = [v for m in window for v in obs.get((d, m), [])]
            if len(values) < min_obs:
                continue
            rows.append(
                {
                    "district_id": d,
                    "month": index_month(target),
                    "median_kzt_m2": round(statistics.median(values)),
                    "period_start": index_month(window[0]),
                    "period_end": index_month(window[-1]),
                    "n_obs": len(values),
                    "method": f"median price_kzt/area_m2, price_kind=full, 12 full months before month, min_obs={min_obs}",
                }
            )
    return rows


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--listings", required=True, nargs="+", type=Path)
    p.add_argument("--price-kinds", required=True, nargs="+", type=Path, help="jsonl с listing_id и price_kind")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--min-obs", type=int, default=5)
    a = p.parse_args(argv)

    listings = [row for path in a.listings for row in read_jsonl(path)]
    kinds = {r["listing_id"]: r.get("price_kind") for path in a.price_kinds for r in read_jsonl(path)}
    rows = compute(listings, kinds, a.min_obs)

    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {a.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
