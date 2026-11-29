"""Метрики на размеченной выборке (ТЗ, раздел 10) и сравнение с базовым вариантом на ключевых словах.

    py -3.12 -m adal.eval                 # val -> data/metrics.json
    py -3.12 -m adal.eval --split train   # справочно
    py -3.12 -m adal.eval --with-llm      # + «правила + LLM» на val и data/hard_cases.jsonl, стоимость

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


# ------------------------------------------------------------------ данные

def load_split(split: str) -> tuple[list[dict], list[dict]]:
    """(объявления, разметка). hard_cases: разметка лежит в поле expected."""
    if split == "hard_cases":
        listings, golds = [], []
        for row in read_jsonl(DATA / "hard_cases.jsonl"):
            exp = row.pop("expected")
            listings.append(row)
            golds.append({"listing_id": row["listing_id"], **exp})
        return listings, golds
    return read_jsonl(DATA / f"listings_{split}.jsonl"), read_jsonl(DATA / f"labels_{split}.jsonl")


def run_split(split: str, registry: Registry, prices: Prices, lookup_date: str, llm=None) -> dict:
    listings, golds = load_split(split)
    preds = {l["listing_id"]: check(l, registry, prices, lookup_date, llm=llm)[0] for l in listings}
    return {"all": compute(golds, preds), "kk_mixed": compute([g for g in golds if g["lang"] != "ru"], preds),
            "n": len(listings)}


def real_section(registry: Registry, prices: Prices, lookup_date: str) -> dict | None:
    """Реальные объявления: результат правил (сейчас), правил + LLM (из сохранённого прогона) и ручная оценка."""
    lp = DATA / "listings_real.jsonl"
    if not lp.exists():
        return None
    listings = read_jsonl(lp)
    llm_path = DATA / "predictions_real_llm.jsonl"
    llm_preds = {p["listing_id"]: p for p in read_jsonl(llm_path)} if llm_path.exists() else {}
    review_path = DATA / "real_review.json"
    review = json.loads(review_path.read_text(encoding="utf-8")) if review_path.exists() else {"items": {}}
    rows = []
    for l in listings:
        p = check(l, registry, prices, lookup_date)[0]
        lp_ = llm_preds.get(l["listing_id"])
        diff = None if lp_ is None else [k for k in ("match_status", "complex_id", "flags", "risk", "price_kind") if lp_[k] != p[k]]
        r = review["items"].get(l["listing_id"], {})
        rows.append({"listing_id": l["listing_id"], "source": l["source"], "complex_text": r.get("complex_text"),
                     "match_status": p["match_status"], "complex_id": p["complex_id"], "flags": p["flags"],
                     "risk": p["risk"], "price_kind": p["price_kind"], "llm_diff": diff,
                     "verdict": r.get("verdict"), "comment": r.get("comment")})
    verdicts = [r["verdict"] for r in rows]
    return {"n": len(rows), "labels": "нет эталонной разметки — ручная оценка", "reviewer": review.get("reviewer"),
            "ok": verdicts.count("ok"), "errors": verdicts.count("error"), "disputed": verdicts.count("disputed"),
            "llm_run_available": bool(llm_preds), "rows": rows}


def llm_section(registry: Registry, prices: Prices, lookup_date: str) -> dict:
    from .llm import LLMClient

    client = LLMClient()
    if not client.enabled:
        return {"enabled": False, "note": "LLM_API_KEY не задан — слой выключен"}
    out: dict = {"enabled": True, "splits": {}}
    n_total = 0
    for split in ("val", "hard_cases"):
        rules = run_split(split, registry, prices, lookup_date)
        with_llm = run_split(split, registry, prices, lookup_date, llm=client)
        keys = ("match_accuracy", "recall_red", "fpr_red", "macro_f1_flags", "weighted_f1_risk", "risk_accuracy")
        out["splits"][split] = {
            "n": rules["n"],
            "rules": {k: rules["all"][k] for k in keys},
            "rules_llm": {k: with_llm["all"][k] for k in keys},
            "gain": {k: (None if rules["all"][k] is None or with_llm["all"][k] is None
                         else round(with_llm["all"][k] - rules["all"][k], 4)) for k in keys},
            "kk_mixed": {"rules": {k: rules["kk_mixed"][k] for k in keys},
                         "rules_llm": {k: with_llm["kk_mixed"][k] for k in keys}},
        }
        n_total += rules["n"]
    out["cost"] = client.cost_report(n_total)
    return out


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
    ap.add_argument("--with-llm", action="store_true", help="добавить режим «правила + LLM» и стоимость")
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
        hc = run_split("hard_cases", registry, prices, a.lookup_date) if (DATA / "hard_cases.jsonl").exists() else None
        if hc:
            payload["hard_cases_rules_only"] = hc
    real = real_section(registry, prices, a.lookup_date)
    if real:
        payload["real"] = real
    if a.with_llm:
        payload["llm"] = llm_section(registry, prices, a.lookup_date)
    elif a.out.exists():  # не затирать прошлый замер с LLM при прогоне только правил
        try:
            prev = json.loads(a.out.read_text(encoding="utf-8"))
            if "llm" in prev:
                payload["llm"] = prev["llm"]
        except (json.JSONDecodeError, OSError):
            pass
    a.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{a.split}: n={payload['n']} (KK+смеш. {payload['n_kk_mixed']}), ошибок правил: {len(res['errors'])}")
    print(table(res))
    if a.with_llm and payload["llm"].get("enabled"):
        print()
        print("Правила vs правила + LLM (взвешенный F1 риска / macro-F1 признаков):")
        for split, v in payload["llm"]["splits"].items():
            print(f"  {split:10} n={v['n']:3}  F1 риска {v['rules']['weighted_f1_risk']} -> {v['rules_llm']['weighted_f1_risk']}"
                  f"   macro-F1 {v['rules']['macro_f1_flags']} -> {v['rules_llm']['macro_f1_flags']}")
        c = payload["llm"]["cost"]
        print(f"  LLM: вызовов {c['llm_calls']}, ошибок {c['errors']}, токенов на 1000 объявлений: "
              f"{c['per_1000_listings']['prompt_tokens']} вход / {c['per_1000_listings']['completion_tokens']} выход")
    elif a.with_llm:
        print()
        print("LLM выключен:", payload["llm"].get("note"))
    print(f"-> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
