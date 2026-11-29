"""Тесты HTTP API (FastAPI TestClient). Данные копируются во временный каталог."""

from __future__ import annotations

import importlib
import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

DATA = Path(__file__).resolve().parents[2] / "data"


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    d = tmp_path_factory.mktemp("data")
    for name in ("registry.csv", "registry_synthetic.csv", "market_prices.csv", "market_prices_synthetic.csv",
                 "listings_val.jsonl", "labels_val.jsonl", "listings_train.jsonl", "labels_train.jsonl"):
        shutil.copy(DATA / name, d / name)
    mp = pytest.MonkeyPatch()
    mp.setenv("ADAL_DATA", str(d))
    mp.setenv("ADAL_USE_LLM", "0")  # без сети в тестах
    mp.setenv("ADAL_REFRESH", "0")
    import api.main as m
    importlib.reload(m)
    yield TestClient(m.app)
    mp.undo()


def test_health(client):
    r = client.get("/health").json()
    assert r["status"] == "ok" and r["registry_objects"] > 0 and r["specialist_rows"] == 53


def test_check_demo_01_with_codex(client):
    r = client.post("/check", json={"text": "ЖК Демо, корпус 1: бронь за 500 000 тенге", "price_kzt": 500000,
                                    "date": "2026-11-27"})
    assert r.status_code == 200
    body = r.json()
    p = body["prediction"]
    assert p["risk"] == "red" and p["flags"] == ["no_permit", "early_booking"]
    codex = {c["key"]: c for c in body["codex"]}
    assert len(codex) == 9
    assert codex["basis"]["status"] == "violated" and codex["basis"]["evidence"]
    assert codex["no_booking"]["status"] == "found_in_text"
    assert codex["identified"]["status"] == "ok"
    assert codex["price_ok"]["status"] == "unconfirmed"
    assert {c["status"] for c in body["codex"]} <= {"ok", "violated", "found_in_text", "not_found_in_text", "unconfirmed", "not_applicable"}
    assert body["object"]["complex_id"] == "DEMO-C1"


def test_check_insufficient(client):
    body = client.post("/check", json={"text": "Вторая башня, внесите бронь."}).json()
    assert body["prediction"]["risk"] == "insufficient_data"
    assert "complex_name" in body["missing"]
    assert body["codex"][0]["status"] == "unconfirmed"


def test_check_completed_not_applicable(client):
    body = client.post("/check", json={"text": "ЖК Демо Сапар, корпус 1, 32А мкр. Ключи сразу.",
                                       "date": "2026-11-20"}).json()
    assert body["prediction"]["risk"] == "not_applicable"
    assert body["message"] == "Дом введён. Проверка долевого строительства неприменима."
    assert {c["key"]: c["status"] for c in body["codex"]}["no_booking"] == "not_applicable"


def test_specialist_sorted_and_grouped(client):
    r = client.get("/specialist", params={"all_dates": True, "group_by_developer": True}).json()
    order = ["red", "yellow", "insufficient_data", "green", "not_applicable"]
    ranks = [order.index(x["risk"]) for x in r["rows"]]
    assert ranks == sorted(ranks) and r["count"] == 53
    assert r["groups"] and sum(g["count"] for g in r["groups"]) == 53
    day = client.get("/specialist").json()
    assert day["date"] == max(day["available_dates"])


def test_batch_upload_replaces_demo(client):
    lines = [
        {"listing_id": "U-1", "date": "2026-11-28", "text": "ЖК Демо Жұлдыз, корпус 1. Бронь 200 000 тенге."},
        {"listing_id": "U-2", "date": "2026-11-28", "text": "Новостройка у моря."},
        {"bad": "row"},
    ]
    payload = "\n".join(json.dumps(x, ensure_ascii=False) for x in lines).encode("utf-8")
    r = client.post("/batch", files={"file": ("b.jsonl", payload, "application/jsonl")})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["processed"] == 2 and len(body["errors"]) == 1
    assert body["risk_counts"]["red"] == 1
    spec = client.get("/specialist", params={"date": "2026-11-28"}).json()
    assert [x["listing_id"] for x in spec["rows"]] == ["U-1", "U-2"]


def test_registry_lists_sources(client):
    r = client.get("/registry", params={"include_synthetic": False}).json()
    assert r["count"] == 18
    permit = [x for x in r["items"] if x["basis_status"] == "permit"]
    assert len(permit) == 5 and all("gov.kz" in x["source_ref"] for x in permit)
    assert all(x["checked_at"] == "2026-11-28" for x in r["items"])


def test_metrics_missing_then_present(client, tmp_path):
    import api.main as m
    p = m.DATA / "metrics.json"
    if p.exists():
        p.unlink()
    assert client.get("/metrics").status_code == 404
    p.write_text(json.dumps({"ok": 1}), encoding="utf-8")
    assert client.get("/metrics").json() == {"ok": 1}


def test_cors_for_frontend(client):
    r = client.options("/check", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_examples_and_check_extras(client, tmp_path):
    ex = client.get("/examples").json()
    assert ex["count"] >= 1
    body = client.post("/check", json={"text": "ЖК Демо Жағалау, блок Б, 11 мкр. Полная цена 14 900 000 тенге.",
                                       "price_kzt": 14900000, "area_m2": 50, "date": "2026-11-20"}).json()
    assert body["price"] == {"district_id": "aktau-11", "month": "2026-11", "median_kzt_m2": 400000}
    assert "price_anomaly" in body["prediction"]["flags"]
    orman = client.post("/check", json={"text": "ЖК Демо Орман, корпус 1, 14 мкр.", "date": "2026-11-20"}).json()
    assert "basis_document" in orman["missing_ui"]
    rows = client.get("/specialist", params={"all_dates": True}).json()["rows"]
    assert all("prediction" in r and "listing" in r for r in rows)


def test_excel_export(client):
    from io import BytesIO

    from openpyxl import load_workbook

    r = client.get("/specialist/export.xlsx", params={"all_dates": True})
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    wb = load_workbook(BytesIO(r.content))
    assert wb.sheetnames == ["Объявления", "Доказательства"]
    ws = wb["Объявления"]
    assert ws["A1"].value == "Приоритет проверки" and ws.freeze_panes == "A2" and ws.auto_filter.ref
    assert ws["F2"].number_format == "DD.MM.YYYY" and ws["E2"].alignment.wrap_text
    assert wb["Доказательства"].max_row > 1
