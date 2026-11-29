"""CLI Adal Kodeks.

    adal check --listings listings_val.jsonl --registry registry.csv [registry_synthetic.csv ...] \
               --prices market_prices.csv [...] --out predictions_val.jsonl
    adal validate --listings listings_val.jsonl --predictions predictions_val.jsonl
    adal eval [--with-llm]
    adal registry-refresh [--every 60] [--data ../data] [--with-llm]   автообновление из data/sources.csv

LLM-слой выключен по умолчанию; --with-llm включает его, если в backend/.env задан LLM_API_KEY.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import date
from pathlib import Path

from .pipeline import check, invalid_quotes
from .registry import Prices, Registry
from .schema import prediction_errors


def read_jsonl(path: Path) -> list[dict]:
    with Path(path).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def cmd_check(a: argparse.Namespace) -> int:
    t0 = time.perf_counter()
    registry = Registry.load(a.registry)
    prices = Prices.load(a.prices)
    listings = read_jsonl(a.listings)
    llm = None
    if a.with_llm:
        from .llm import LLMClient

        llm = LLMClient()
        if not llm.enabled:
            print("adal check: LLM_API_KEY не задан — LLM-слой выключен, работают только правила", file=sys.stderr)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    bad = 0
    with out.open("w", encoding="utf-8", newline="\n") as f:
        for l in listings:
            pred, _ = check(l, registry, prices, a.lookup_date, llm=llm)
            if invalid_quotes(l, pred):  # не должно случаться: защита правила ТЗ 5.3
                bad += 1
            f.write(json.dumps(pred, ensure_ascii=False) + "\n")
    dt = time.perf_counter() - t0
    print(f"adal check: {len(listings)} объявлений -> {out} за {dt:.1f} с; неточных цитат: {bad}", file=sys.stderr)
    if llm is not None and llm.enabled:
        st = llm.stats
        print(f"adal check: LLM вызовов {st.calls}, ошибок {st.errors}, добавлено флагов {st.accepted}", file=sys.stderr)
    return 1 if bad else 0


def cmd_validate(a: argparse.Namespace) -> int:
    listings = {l["listing_id"]: l for l in read_jsonl(a.listings)}
    preds = read_jsonl(a.predictions)
    errors: list[str] = []
    seen = set()
    for p in preds:
        lid = p.get("listing_id")
        seen.add(lid)
        errors += [f"[{lid}] {e}" for e in prediction_errors(p)]
        l = listings.get(lid)
        if l is None:
            errors.append(f"[{lid}] нет такого объявления во входном файле")
            continue
        for q in invalid_quotes(l, p):
            errors.append(f"[{lid}] цитата не является точной подстрокой текста: {q!r}")
    for lid in sorted(set(listings) - seen):
        errors.append(f"[{lid}] нет предсказания")
    if errors:
        print(f"ОШИБКИ ({len(errors)}):")
        for e in errors[:200]:
            print("  - " + e)
        return 1
    print(f"OK: {len(preds)} предсказаний, все цитаты — точные подстроки, формат соответствует ТЗ 5.2")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="adal", description="Adal Kodeks: приоритет проверки объявлений о новостройках")
    sub = p.add_subparsers(dest="command", required=True)

    c = sub.add_parser("check", help="Проверить объявления и записать предсказания (JSONL)")
    c.add_argument("--listings", required=True, type=Path)
    c.add_argument("--registry", required=True, nargs="+", type=Path, help="один или несколько registry*.csv")
    c.add_argument("--prices", required=True, nargs="+", type=Path, help="один или несколько market_prices*.csv")
    c.add_argument("--out", required=True, type=Path)
    c.add_argument("--lookup-date", default=date.today().isoformat(), help="дата версии реестра для evidence lookup")
    c.add_argument("--with-llm", action="store_true", help="искать перефразированные схемы через LLM (нужен ключ в .env)")
    c.set_defaults(func=cmd_check)

    v = sub.add_parser("validate", help="Проверить формат предсказаний и точность цитат")
    v.add_argument("--listings", required=True, type=Path)
    v.add_argument("--predictions", required=True, type=Path)
    v.set_defaults(func=cmd_validate)

    e = sub.add_parser("eval", help="Метрики на валидации -> data/metrics.json")
    e.add_argument("--split", default="val")
    e.add_argument("--with-llm", action="store_true")
    e.set_defaults(func=cmd_eval)

    r = sub.add_parser("registry-refresh", help="Автообновление реестра и СМИ из data/sources.csv")
    r.add_argument("--data", default=str(Path(__file__).resolve().parents[2] / "data"))
    r.add_argument("--every", type=float, default=0, help="повторять каждые N минут (0 — один проход)")
    r.add_argument("--with-llm", action="store_true", help="проверяющая модель для автообновлений (LLM_MODEL_VERIFY)")
    r.set_defaults(func=cmd_registry_refresh)
    return p


def cmd_eval(a: argparse.Namespace) -> int:
    from .eval import main as eval_main

    return eval_main(["--split", a.split] + (["--with-llm"] if a.with_llm else []))


def cmd_registry_refresh(a: argparse.Namespace) -> int:
    from .refresh import run_once

    data = Path(a.data)
    llm = None
    if a.with_llm:
        from .llm import LLMClient

        llm = LLMClient()
    while True:
        registry = Registry.load(sorted(data.glob("registry*.csv")))
        summary = run_once(data, registry, llm=llm)
        print(f"registry-refresh {time.strftime('%Y-%m-%d %H:%M:%S')}: {summary}", flush=True)
        if not a.every:
            return 0
        time.sleep(a.every * 60)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    a = build_parser().parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    raise SystemExit(main())
