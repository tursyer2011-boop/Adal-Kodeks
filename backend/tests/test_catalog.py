"""Заявки на добавление ЖК (без персональных данных), добавление в реестр специалистом, каталог ЖК."""

from __future__ import annotations

import importlib
import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

DATA = Path(__file__).resolve().parents[2] / "data"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    for n in ("registry.csv", "registry_synthetic.csv", "market_prices.csv", "market_prices_synthetic.csv",
              "listings_val.jsonl", "labels_val.jsonl", "listings_train.jsonl", "labels_train.jsonl",
              "listings_real.jsonl", "media_mentions.csv", "developer_links.csv"):
        shutil.copy(DATA / n, tmp_path / n)
    monkeypatch.setenv("ADAL_DATA", str(tmp_path))
    monkeypatch.setenv("ADAL_USE_LLM", "0")
    monkeypatch.setenv("ADAL_REFRESH", "0")
    import api.main as m

    importlib.reload(m)
    return TestClient(m.app), tmp_path


def test_request_has_no_personal_data(env):
    client, d = env
    r = client.post("/requests", json={"name": "ЖК Новый Берег", "address": "Актау, 33 мкр",
                                       "comment": "звоните +7 701 123 45 67, mail me@x.kz, ИИН 900101300123, https://krisha.kz/a/1"})
    assert r.status_code == 200
    row = json.loads((d / "requests.jsonl").read_text(encoding="utf-8").splitlines()[0])
    raw = json.dumps(row, ensure_ascii=False)
    for bad in ("701 123", "me@x.kz", "900101300123", "krisha.kz"):
        assert bad not in raw
    assert row["name"] == "ЖК Новый Берег" and row["status"] == "new"
    assert set(row) >= {"id", "ts", "name", "address", "developer", "comment", "status"}


def test_not_found_listing_then_request_then_add_to_registry(env):
    client, d = env
    text = "Продаю квартиру в ЖК Новый Берег, 33 мкр, дом 5, корпус 2. Цена 25 000 000 тг."
    first = client.post("/check", json={"text": text, "date": "2026-11-29"}).json()
    assert first["prediction"]["complex_id"] is None  # статус не угадываем
    req = client.post("/requests", json={"name": "Новый Берег", "address": "Актау, 33 мкр, дом 5"}).json()
    assert client.get("/requests").json()["items"][0]["id"] == req["id"]

    bad = client.post(f"/requests/{req['id']}/add", json={"name": "Новый Берег", "source_url": "нет ссылки", "accessed": "2026-11-30"})
    assert bad.status_code == 422  # без ссылки на источник нельзя
    ok = client.post(f"/requests/{req['id']}/add", json={"name": "Новый Берег", "developer": "", "address": "г. Актау, 33 мкр., дом 5",
                                                       "source_url": "https://example.gov.kz/news/1", "accessed": "2026-11-30"})
    assert ok.status_code == 200 and ok.json()["status"] == "added"
    cid = ok.json()["complex_id"]
    again = client.post(f"/requests/{req['id']}/add", json={"name": "Новый Берег", "source_url": "https://example.gov.kz/news/1",
                                                          "accessed": "2026-11-30"})
    assert again.status_code == 409

    item = next(i for i in client.get("/catalog").json()["items"] if i["complex_id"] == cid)
    assert item["construction_status"] == "unknown" and item["basis_status"] == "unknown"
    assert item["source_ref"] == "https://example.gov.kz/news/1 (обращение 2026-11-30)" and item["added_by_request"] is True
    # Кодекс по-прежнему не ставит ✓ без основания: статус unknown
    after = client.post("/check", json={"text": text, "date": "2026-12-01"}).json()
    if after["prediction"]["complex_id"] == cid:
        assert after["object"]["basis_status"] == "unknown" and after["prediction"]["risk"] != "green"


def test_catalog_counts_and_links(env):
    client, d = env
    body = client.get("/catalog").json()
    import csv

    real_ids = {r["complex_id"] for r in csv.DictReader((d / "registry.csv").open(encoding="utf-8"))}
    assert body["count"] == len(real_ids) and {i["complex_id"] for i in body["items"]} == real_ids
    assert all(i["links"] == [] for i in body["items"])  # строка-образец «ПРИМЕР» не загружается
    real_listings = sum(1 for _ in (d / "listings_real.jsonl").open(encoding="utf-8") if _.strip())
    assert sum(i["listings"] for i in body["items"]) <= real_listings + 53
    assert any(i["listings"] > 0 for i in body["items"])


def test_catalog_developer_links_from_file_only(env, monkeypatch):
    client, d = env
    with (d / "developer_links.csv").open("a", encoding="utf-8") as f:
        f.write("AKT-MANHATTAN,site,https://manhattan.example.kz,официальный сайт (обращение 2026-11-30)\n")
        f.write("AKT-DOSTYQ,video,javascript:alert(1),плохая ссылка\n")
    body = client.get("/catalog").json()
    man = next(i for i in body["items"] if i["complex_id"] == "AKT-MANHATTAN")
    dos = next(i for i in body["items"] if i["complex_id"] == "AKT-DOSTYQ")
    assert man["links"] == [{"complex_id": "AKT-MANHATTAN", "type": "site", "url": "https://manhattan.example.kz",
                             "source": "официальный сайт (обращение 2026-11-30)"}]
    assert dos["links"] == []  # не http(s) — отбрасывается
