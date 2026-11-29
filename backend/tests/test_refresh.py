"""Автообновление реестра: robots.txt, СМИ не меняют статус, точные цитаты, откат, расхождение моделей."""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import pytest

from adal.registry import Registry
from adal.refresh import Store, run_once

DATA = Path(__file__).resolve().parents[2] / "data"

OFFICIAL_LIST = '<a href="/org/prok/press/news/details/111">новость</a>'
OFFICIAL_PAGE = ("<html><title>Прокуратура</title><body>В настоящее время разрешения на привлечение средств дольщиков "
                 "выданы по жилому комплексу «Manhattan» – 41 мкр. Остальное.</body></html>")
ABSENT_PAGE = ("<html><title>Прокуратура</title><body>Застройщик ЖК «Manhattan» привлекал деньги без разрешения на привлечение "
               "денег дольщиков. Материалы направлены в суд.</body></html>")
RSS = """<?xml version="1.0"?><rss><channel>
<item><title>Новости Актау</title><link>https://news.example/1</link><pubDate>Mon, 30 Nov 2026 10:00:00 +0500</pubDate>
<description>Жители жалуются на ЖК Manhattan: застройщик привлекал деньги без разрешения на привлечение средств дольщиков.</description></item>
</channel></rss>"""


def make_env(tmp: Path, sources: list[dict], robots: str = "User-agent: *\nAllow: /\n", page: str = OFFICIAL_PAGE):
    shutil.copy(DATA / "registry.csv", tmp / "registry.csv")
    with (tmp / "sources.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["source_id", "type", "name", "url", "status", "checked_at", "note"])
        w.writeheader()
        for s in sources:
            w.writerow({"checked_at": "2026-11-30", "note": "", "status": "ok", **s})

    def fetch(url: str) -> str:
        if url.endswith("/robots.txt"):
            return robots
        if "rss" in url:
            return RSS
        if "details" in url:
            return page
        return OFFICIAL_LIST

    return fetch


def reg(tmp: Path) -> Registry:
    return Registry.load(sorted(tmp.glob("registry*.csv")))


OFFICIAL = {"source_id": "prok", "type": "official", "name": "Прокуратура", "url": "https://gov.example/org/prok/press/news/1?lang=ru"}
MEDIA = {"source_id": "news", "type": "rss", "name": "Новости", "url": "https://news.example/rss.xml"}


def test_robots_disallow_is_skipped(tmp_path):
    fetch = make_env(tmp_path, [MEDIA], robots="User-agent: *\nDisallow: /\n")
    s = run_once(tmp_path, reg(tmp_path), fetch=fetch, delay=0)
    assert s["skipped_robots"] == 1 and s["items"] == 0
    log = Store(tmp_path).read_jsonl(tmp_path / "registry_log.jsonl")
    assert log[0]["type"] == "skip_robots" and "robots" in log[0]["reason"]


def test_media_never_changes_registry(tmp_path):
    fetch = make_env(tmp_path, [MEDIA])
    before = reg(tmp_path).get("AKT-MANHATTAN").record_at("2026-11-30").basis_status
    s = run_once(tmp_path, reg(tmp_path), fetch=fetch, delay=0)
    assert s["media_added"] == 1 and s["auto_updates"] == 0
    assert not (tmp_path / "registry_auto.csv").exists()
    assert reg(tmp_path).get("AKT-MANHATTAN").record_at("2026-11-30").basis_status == before
    rows = list(csv.DictReader((tmp_path / "media_mentions.csv").open(encoding="utf-8")))
    assert rows[0]["complex_id"] == "AKT-MANHATTAN" and "не доказано" in rows[0]["comment"]
    assert rows[0]["quote"] in RSS  # точная подстрока источника


def test_official_same_status_is_only_confirmed(tmp_path):
    fetch = make_env(tmp_path, [OFFICIAL])  # Manhattan уже permit в реестре
    s = run_once(tmp_path, reg(tmp_path), fetch=fetch, delay=0)
    assert s["auto_updates"] == 0
    log = Store(tmp_path).read_jsonl(tmp_path / "registry_log.jsonl")
    assert any(e["type"] == "confirmed" and e["complex_id"] == "AKT-MANHATTAN" for e in log)


def test_official_auto_update_and_rollback(tmp_path):
    fetch = make_env(tmp_path, [OFFICIAL], page=ABSENT_PAGE)
    s = run_once(tmp_path, reg(tmp_path), fetch=fetch, delay=0)
    assert s["auto_updates"] == 1
    r = reg(tmp_path).get("AKT-MANHATTAN").record_at("2099-01-01")
    assert r.basis_status == "confirmed_absent" and "автоматически" in r.raw["notes"]
    ev = next(e for e in Store(tmp_path).read_jsonl(tmp_path / "registry_log.jsonl") if e["type"] == "auto_update")
    from adal.refresh import _clean

    assert ev["quote"] in _clean(ABSENT_PAGE)  # цитата — точная подстрока прочитанного текста источника
    assert Store(tmp_path).rollback(ev["id"]) is True
    assert reg(tmp_path).get("AKT-MANHATTAN").record_at("2099-01-01").basis_status == "permit"
    assert Store(tmp_path).rollback(ev["id"]) is False  # повторный откат невозможен


class Disagree:
    has_verifier = True

    def verify(self, text, claim):
        return False


def test_model_disagreement_goes_to_suggestions(tmp_path):
    fetch = make_env(tmp_path, [OFFICIAL], page=ABSENT_PAGE)
    s = run_once(tmp_path, reg(tmp_path), llm=Disagree(), fetch=fetch, delay=0)
    assert s["auto_updates"] == 0 and s["suggestions"] == 1
    sug = Store(tmp_path).read_jsonl(tmp_path / "suggestions.jsonl")
    assert sug[0]["candidate"] == "confirmed_absent" and "не подтвердила" in sug[0]["reason"]
    assert not (tmp_path / "registry_auto.csv").exists()


def test_quote_not_substring_is_dropped(tmp_path, monkeypatch):
    import adal.refresh as R

    fetch = make_env(tmp_path, [MEDIA])
    monkeypatch.setattr(R, "find_mentions", lambda text, registry: [("AKT-MANHATTAN", "этой фразы нет в тексте")])
    s = run_once(tmp_path, reg(tmp_path), fetch=fetch, delay=0)
    assert s["media_added"] == 0
    log = Store(tmp_path).read_jsonl(tmp_path / "registry_log.jsonl")
    assert log[0]["type"] == "drop_quote"


def test_llm_flag_needs_verifier_agreement():
    from adal.extract import TextFlag
    from adal.pipeline import check

    class LLM:
        enabled = True
        has_verifier = True

        def extract_schemes(self, text):
            return [TextFlag("early_booking", "закрепим квартиру за вами")]

        def verify(self, text, claim):
            return False

    registry = Registry.load([DATA / "registry.csv", DATA / "registry_synthetic.csv"])
    from adal.registry import Prices

    prices = Prices.load([DATA / "market_prices.csv"])
    listing = {"listing_id": "T", "source": "t", "date": "2026-11-27", "text": "ЖК Демо, корпус 1: закрепим квартиру за вами",
               "price_kzt": None, "area_m2": None, "address_raw": None, "district_id": None}
    pred, ctx = check(listing, registry, prices, llm=LLM())
    assert "early_booking" not in pred["flags"]
    assert ctx.llm_suggestions and ctx.llm_suggestions[0]["flag"] == "early_booking"


def test_api_refresh_endpoints(tmp_path, monkeypatch):
    import importlib

    from fastapi.testclient import TestClient

    for n in ("registry.csv", "registry_synthetic.csv", "market_prices.csv", "market_prices_synthetic.csv",
              "listings_val.jsonl", "labels_val.jsonl", "listings_train.jsonl", "labels_train.jsonl", "media_mentions.csv"):
        shutil.copy(DATA / n, tmp_path / n)
    fetch = make_env(tmp_path, [OFFICIAL], page=ABSENT_PAGE)
    monkeypatch.setenv("ADAL_DATA", str(tmp_path))
    monkeypatch.setenv("ADAL_USE_LLM", "0")
    monkeypatch.setenv("ADAL_REFRESH", "0")
    import api.main as m

    importlib.reload(m)
    import adal.refresh as R

    monkeypatch.setattr(R, "_fetch", fetch)
    orig = R.run_once
    monkeypatch.setattr(R, "run_once", lambda data, registry, llm=None: orig(data, registry, llm=llm, fetch=fetch, delay=0))
    c = TestClient(m.app)
    assert c.post("/refresh/run").json()["summary"]["auto_updates"] == 1
    st = c.get("/refresh/status").json()
    ev = next(e for e in st["log"] if e["type"] == "auto_update")
    assert st["last_run"] and ev["rolled_back"] is False
    assert c.post(f"/refresh/rollback/{ev['id']}").json()["ok"] is True
    assert next(e for e in c.get("/refresh/status").json()["log"] if e["type"] == "auto_update")["rolled_back"] is True
    json.dumps(st)
