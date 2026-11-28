"""Метрики на размеченной выборке (ТЗ, раздел 10) и сравнение с базовым вариантом на ключевых словах.

    py -3.12 -m adal.eval                 # val -> data/metrics.json
    py -3.12 -m adal.eval --split train   # справочно

Метрики: точность сопоставления (match_status + complex_id), recall(red), FPR(red), macro-F1 по 9 признакам,
взвешенный F1 риска (2*F1_red + F1_yellow + F1_green + F1_insufficient_data + F1_not_applicable) / 6,
где F1 = 2TP / (2TP + FP + FN); отдельно для казахских и смешанных текстов.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from .pipeline import FLAG_ORDER, check
from .price import is_anomaly
from .registry import Prices, Registry
from .risk import construction_scope, risk_level

DATA = Path(__file__).resolve().parents[2] / "data"
RISKS = ["red", "yellow", "green", "insufficient_data", "not_applicable"]


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def f1(tp: int, fp: int, fn: int) -> float | None:
    d = 2 * tp + fp + fn
    return None if d == 0 else 2 * tp / d


def compute(golds: list[dict], preds: dict[str, dict]) -> dict:
    n = len(golds)
    if n == 0:
        return {"n": 0}
    match_ok = sum((preds[g["listing_id"]]["match_status"], preds[g["listing_id"]]["complex_id"])
                   == (g["match_status"], g["complex_id"]) for g in golds)

    def counts(pos_gold, pos_pred):
        tp = sum(a and b for a, b in zip(pos_gold, pos_pred))
        fp = sum((not a) and b for a, b in zip(pos_gold, pos_pred))
        fn = sum(a and (not b) for a, b in zip(pos_gold, pos_pred))
        return tp, fp, fn

    risk_f1 = {}
    for r in RISKS:
        tp, fp, fn = counts([g["risk"] == r for g in golds], [preds[g["listing_id"]]["risk"] == r for g in golds])
        risk_f1[r] = f1(tp, fp, fn)
    tp, fp, fn = counts([g["risk"] == "red" for g in golds], [preds[g["listing_id"]]["risk"] == "red" for g in golds])
    neg = sum(g["risk"] != "red" for g in golds)
    pos = tp + fn

    flag_f1 = {}
    for fl in FLAG_ORDER:
        tp_, fp_, fn_ = counts([fl in g["flags"] for g in golds], [fl in preds[g["listing_id"]]["flags"] for g in golds])
        flag_f1[fl] = f1(tp_, fp_, fn_)
    valid_flags = [v for v in flag_f1.values() if v is not None]
    w = lambda r: risk_f1[r] if risk_f1[r] is not None else 0.0  # noqa: E731
    return {
        "n": n,
        "match_accuracy": round(match_ok / n, 4),
        "recall_red": None if pos == 0 else round(tp / pos, 4),
        "fpr_red": None if neg == 0 else round(fp / neg, 4),
        "macro_f1_flags": round(sum(valid_flags) / len(valid_flags), 4) if valid_flags else None,
        "weighted_f1_risk": round((2 * w("red") + w("yellow") + w("green") + w("insufficient_data")
                                   + w("not_applicable")) / 6, 4),
        "risk_accuracy": round(sum(preds[g["listing_id"]]["risk"] == g["risk"] for g in golds) / n, 4),
        "f1_by_risk": {k: (None if v is None else round(v, 4)) for k, v in risk_f1.items()},
        "f1_by_flag": {k: (None if v is None else round(v, 4)) for k, v in flag_f1.items()},
    }


# ------------------------------------------------------------------ базовый вариант на ключевых словах

_KW = {
    "early_booking": re.compile(r"брон|задат|кепілпұл", re.I),
    "preliminary_contract": re.compile(r"предварительн|алдын ала", re.I),
    "direct_installment": re.compile(r"рассрочк|бөліп төле", re.I),
    "share_scheme": re.compile(r"паев|жск|тқк|инвест|пай ", re.I),
}


def baseline(listing: dict, registry: Registry, prices: Prices) -> dict:
    """Наивный вариант: подстрока названия, ключевые слова без учёта отрицаний, любая цена = полная."""
    text = listing["text"]
    low = text.lower()
    cx = None
    for c in registry:
        if any(len(n) >= 4 and n.lower().replace("жк ", "").replace(" тк", "") in low for n in c.names):
            cx = c
            break
    status = "matched" if cx else "insufficient_data"
    rec = cx.record_at(listing["date"]) if cx else None
    cstatus = rec.construction_status if rec else "unknown"
    basis = rec.basis_status if rec else "unknown"
    flags = [f for f, rx in _KW.items() if rx.search(low)]
    if rec and basis == "confirmed_absent":
        flags.append("no_permit")
    if rec and cstatus == "completed":
        flags.append("completed")
    med = prices.median(listing.get("district_id"), listing["date"][:7])
    if med and listing.get("price_kzt") and listing.get("area_m2") and is_anomaly(listing["price_kzt"], listing["area_m2"], med):
        flags.append("price_anomaly")
    fs = set(flags)
    return {"listing_id": listing["listing_id"], "complex_id": cx.complex_id if cx else None, "match_status": status,
            "construction_scope": construction_scope(status, cstatus), "flags": sorted(fs, key=FLAG_ORDER.index),
            "risk": risk_level(fs, status, cstatus, basis)}


# ------------------------------------------------------------------ запуск

def evaluate(split: str, registry: Registry, prices: Prices, lookup_date: str) -> dict:
    listings = read_jsonl(DATA / f"listings_{split}.jsonl")
    golds = read_jsonl(DATA / f"labels_{split}.jsonl")
    ours = {l["listing_id"]: check(l, registry, prices, lookup_date)[0] for l in listings}
    base = {l["listing_id"]: baseline(l, registry, prices) for l in listings}
    text = {l["listing_id"]: l["text"] for l in listings}
    subsets = {"all": golds, "kk_mixed": [g for g in golds if g["lang"] != "ru"], "ru": [g for g in golds if g["lang"] == "ru"]}
    res = {k: {"ours": compute(v, ours), "baseline": compute(v, base)} for k, v in subsets.items()}
    errors = []
    for g in golds:
        p = ours[g["listing_id"]]
        diff = {k: {"expected": g[k], "got": p[k]} for k in ("match_status", "complex_id", "risk")
                if g[k] != p[k]}
        if set(g["flags"]) != set(p["flags"]):
            diff["flags"] = {"expected": g["flags"], "got": p["flags"]}
        if diff:
            errors.append({"listing_id": g["listing_id"], "lang": g["lang"], "case": g["case"],
                           "text": text[g["listing_id"]], "diff": diff})
    res["errors"] = errors
    res["synthetic_share"] = round(sum(l["source"] == "synthetic" for l in listings) / len(listings), 4)
    return res


def table(res: dict) -> str:
    rows = [("Точность сопоставления", "match_accuracy"), ("Recall(red)", "recall_red"), ("FPR(red)", "fpr_red"),
            ("Macro-F1 по 9 признакам", "macro_f1_flags"), ("Взвешенный F1 риска", "weighted_f1_risk")]
    fmt = lambda v: "—" if v is None else f"{v:.3f}"  # noqa: E731
    out = ["| Метрика | Правила (все) | Ключевые слова (все) | Правила (KK+смеш.) | Ключевые слова (KK+смеш.) |",
           "|---|---|---|---|---|"]
    for title, k in rows:
        out.append(f"| {title} | {fmt(res['all']['ours'][k])} | {fmt(res['all']['baseline'][k])} | "
                   f"{fmt(res['kk_mixed']['ours'][k])} | {fmt(res['kk_mixed']['baseline'][k])} |")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", default="val")
    ap.add_argument("--out", type=Path, default=DATA / "metrics.json")
    ap.add_argument("--lookup-date", default="2026-11-28")
    a = ap.parse_args(argv)
    registry = Registry.load(sorted(DATA.glob("registry*.csv")))
    prices = Prices.load(sorted(DATA.glob("market_prices*.csv")))
    res = evaluate(a.split, registry, prices, a.lookup_date)
    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "split": a.split,
        "n": res["all"]["ours"]["n"],
        "n_kk_mixed": res["kk_mixed"]["ours"]["n"],
        "synthetic_share": res["synthetic_share"],
        "llm": "не используется (только правила)",
        "metrics": {k: res[k] for k in ("all", "kk_mixed", "ru")},
        "errors": res["errors"],
        "caveat": ("Выборка полностью синтетическая; генератор данных и правила писала одна команда, поэтому "
                   "цифры завышены и не отражают качество на реальных объявлениях."),
    }
    if a.split == "val":
        tr = evaluate("train", registry, prices, a.lookup_date)
        payload["train_reference"] = {"all": tr["all"], "errors": len(tr["errors"])}
    a.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{a.split}: n={payload['n']} (KK+смеш. {payload['n_kk_mixed']}), ошибок правил: {len(res['errors'])}")
    print(table(res))
    print(f"-> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
