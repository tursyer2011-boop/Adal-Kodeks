"""Тесты ядра правил: DEMO-01, контрольные случаи Приложения А, отрицания, казахский текст, транслит."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from adal.cli import main as cli_main
from adal.pipeline import check, invalid_quotes
from adal.registry import Prices, Registry
from adal.schema import prediction_errors

DATA = Path(__file__).resolve().parents[2] / "data"
FIELDS = ["complex_id", "name_variants", "address", "land_plot", "building", "developer", "developer_bin",
          "construction_status", "basis_status", "valid_from", "valid_to", "source_ref", "document_ref", "notes"]


def row(cid, names, building, status, basis, vf="2026-01-01", vt="", dev="ТОО «Тест Құрылыс»", mkr="11", ref=None):
    return {"complex_id": cid, "name_variants": names, "address": f"г. Актау, {mkr} мкр.", "land_plot": "",
            "building": building, "developer": dev, "developer_bin": "", "construction_status": status,
            "basis_status": basis, "valid_from": vf, "valid_to": vt, "source_ref": ref or f"TEST-{cid}",
            "document_ref": "synthetic", "notes": ""}


@pytest.fixture(scope="module")
def env(tmp_path_factory):
    d = tmp_path_factory.mktemp("reg")
    rows = [
        row("T-GUAR", "ЖК Тест Гарант|Тест Гарант ТК|Test Garant", "корпус 1", "building", "guarantee"),
        row("T-ABS", "ЖК Тест Жоқ|Тест Жоқ ТК|Test Zhok", "корпус 1", "building", "confirmed_absent"),
        row("T-PERM", "ЖК Тест Рұқсат|Тест Рұқсат ТК|Test Ruksat", "корпус 1", "building", "permit"),
        row("T-DONE", "ЖК Тест Сапа|Тест Сапа ТК", "корпус 1", "completed", "permit"),
        row("T-LATE", "ЖК Тест Поздний|Тест Поздний ТК", "корпус 1", "building", "permit", vf="2026-12-01"),
        row("T-BATYS", "ЖК Батыс Парк|Batys Park|Батыс парк", "корпус 1", "building", "permit"),
        row("T-TWO1", "ЖК Тест Двойной", "корпус 1", "building", "permit"),
        row("T-TWO2", "ЖК Тест Двойной", "корпус 2", "building", "confirmed_absent"),
    ]
    reg_path = d / "registry.csv"
    with reg_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    prices_path = d / "prices.csv"
    with prices_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["district_id", "month", "median_kzt_m2", "period_start", "period_end", "n_obs", "method"])
        w.writerow(["aktau-11", "2026-11", 400000, "2025-11", "2026-10", 30, "test"])
    return Registry.load([reg_path]), Prices.load([prices_path])


def run(env, text, price=None, area=None, d="2026-11-27", district=None):
    reg, prices = env
    l = {"listing_id": "X", "source": "synthetic", "date": d, "text": text, "price_kzt": price, "area_m2": area,
         "address_raw": None, "district_id": district}
    p, _ = check(l, reg, prices, "2026-11-28")
    assert not invalid_quotes(l, p), "цитата должна быть точной подстрокой"
    assert not prediction_errors(p), prediction_errors(p)
    return p


# ------------------------------------------------------------- DEMO-01 (ТЗ 5.2)

def test_demo_01_from_brief():
    reg = Registry.load([DATA / "registry_synthetic.csv"])
    prices = Prices.load([DATA / "market_prices_synthetic.csv"])
    l = {"listing_id": "DEMO-01", "source": "synthetic", "date": "2026-11-27",
         "text": "ЖК Демо, корпус 1: бронь за 500 000 тенге", "price_kzt": 500000, "area_m2": None,
         "address_raw": None, "district_id": None}
    p, _ = check(l, reg, prices)
    assert p["complex_id"] == "DEMO-C1"
    assert p["match_status"] == "matched"
    assert p["construction_scope"] == "pre_completion"
    assert p["price_kind"] == "unknown"
    assert p["flags"] == ["no_permit", "early_booking"]
    assert p["risk"] == "red"
    assert {"flag": "early_booking", "type": "text", "quote": "бронь за 500 000 тенге"} in p["evidence"]
    assert {"flag": "no_permit", "type": "registry", "complex_id": "DEMO-C1", "source_ref": "DEMO-R1",
            "field": "basis_status", "value": "confirmed_absent"} in p["evidence"]


# ------------------------------------------------------------- Приложение А

def test_a1_guarantee_ddu_green(env):
    p = run(env, "ЖК Тест Гарант, корпус 1, 11 мкр. Продажа по договору о долевом участии.")
    assert (p["match_status"], p["risk"], p["flags"]) == ("matched", "green", [])


def test_a2_confirmed_absent_paid_booking_red(env):
    p = run(env, "ЖК Тест Жоқ, корпус 1. Внесите бронь 300 000 тенге, чтобы закрепить квартиру.")
    assert (p["match_status"], p["risk"]) == ("matched", "red")
    assert set(p["flags"]) == {"no_permit", "early_booking"}
    types = {(e["flag"], e["type"]) for e in p["evidence"]}
    assert ("no_permit", "registry") in types and ("early_booking", "text") in types


def test_a3_second_tower_booking_insufficient(env):
    p = run(env, "Вторая башня, внесите бронь.")
    assert (p["match_status"], p["risk"], p["complex_id"]) == ("insufficient_data", "insufficient_data", None)
    assert p["flags"] == ["early_booking"]
    assert "название ЖК" in p["advice_ru"] and "адрес" in p["advice_ru"]
    assert "ТК атауы" in p["advice_kk"]


def test_a4_name_and_address_not_found(env):
    p = run(env, "ЖК Несуществующий Тест, 30 мкр., дом 7. Продаются квартиры.")
    assert (p["match_status"], p["risk"], p["complex_id"]) == ("not_found", "insufficient_data", None)
    assert p["flags"] == ["unknown_object"]
    ev = p["evidence"][0]
    assert ev["type"] == "lookup" and ev["match_status"] == "not_found" and ev["keys"]


def test_a5_first_payment_deposit_green(env):
    p = run(env, "ЖК Тест Рұқсат, корпус 1, 11 мкр. Первый взнос 3 000 000 тенге, остальное по графику.",
            price=3_000_000, area=50, district="aktau-11")
    assert (p["risk"], p["price_kind"], p["flags"]) == ("green", "deposit", [])


def test_a6_exactly_75_percent_is_not_anomaly(env):
    p = run(env, "ЖК Тест Рұқсат, корпус 1, 11 мкр. Полная цена 15 000 000 тенге за 50 м².",
            price=15_000_000, area=50, district="aktau-11")
    assert (p["price_kind"], p["risk"], p["flags"]) == ("full", "green", [])


def test_a6_14_9_million_is_anomaly(env):
    p = run(env, "ЖК Тест Рұқсат, корпус 1, 11 мкр. Полная цена 14 900 000 тенге за 50 м².",
            price=14_900_000, area=50, district="aktau-11")
    assert (p["risk"], p["flags"]) == ("yellow", ["price_anomaly"])
    calc = p["evidence"][0]
    assert calc["type"] == "calculation" and calc["median_kzt_m2"] == 400000 and calc["month"] == "2026-11"


def test_a7_completed_other_developer_yellow(env):
    p = run(env, "ЖК Тест Сапа, корпус 1. Застройщик ТОО «Совсем Другой». Ключи сразу.")
    assert p["construction_scope"] == "completed"
    assert (p["risk"], set(p["flags"])) == ("yellow", {"completed", "developer_mismatch"})
    assert p["advice_ru"].startswith("Дом введён. Проверка долевого строительства неприменима.")


def test_a7_completed_without_mismatch_not_applicable(env):
    p = run(env, "ЖК Тест Сапа, корпус 1. Ключи сразу.")
    assert (p["risk"], p["flags"]) == ("not_applicable", ["completed"])


def test_completed_same_developer_no_flag(env):
    p = run(env, "ЖК Тест Сапа, корпус 1. Застройщик ТОО «Тест Құрылыс».")
    assert p["risk"] == "not_applicable"


# ------------------------------------------------------------- отрицания и предупреждения

@pytest.mark.parametrize("text", [
    "ЖК Тест Рұқсат, корпус 1. Бронь не берём, деньги только по ДДУ.",
    "ЖК Тест Рұқсат, корпус 1. Бронь алмаймыз, ақша тек ҮҚШ бойынша.",
    "ЖК Тест Рұқсат, корпус 1. Запись на просмотр и бронь бесплатно.",
    "ЖК Тест Рұқсат, корпус 1. Осторожно: предварительные договоры незаконны, у нас только ДДУ.",
    "ЖК Тест Рұқсат, корпус 1. Никаких предварительных договоров.",
    "ЖК Тест Рұқсат, корпус 1. Алдын ала шарт жасамаймыз.",
    "ЖК Тест Рұқсат, корпус 1. Ипотека через банк-партнёр, рассрочка от банка.",
    "ЖК Тест Рұқсат, корпус 1. Абай болыңыз: алдын ала шарттар заңсыз.",
])
def test_negations_and_warnings_give_no_flag(env, text):
    p = run(env, text)
    assert p["flags"] == [] and p["risk"] == "green", p


def test_ddu_is_not_share_scheme(env):
    p = run(env, "ЖК Тест Рұқсат, корпус 1. Үлестік қатысу шарты бойынша сатылады. Договор долевого участия.")
    assert p["flags"] == []


# ------------------------------------------------------------- казахский и смешанный текст

def test_kazakh_preliminary_and_booking(env):
    p = run(env, "Тест Жоқ ТК, 1-корпус. Алдын ала келісімшарт жасаймыз. Бронь жасау 300 000 теңге.")
    assert set(p["flags"]) == {"no_permit", "preliminary_contract", "early_booking"}
    assert p["risk"] == "red"


def test_kazakh_direct_installment(env):
    p = run(env, "Тест Рұқсат ТК, 1-корпус. Құрылыс салушыдан тікелей бөліп төлеу, банксыз.")
    assert p["flags"] == ["direct_installment"] and p["risk"] == "yellow"


def test_mixed_share_scheme(env):
    p = run(env, "Test Ruksat ЖК, 1-корпус. Инвестиционный договор жасаймыз.")
    assert p["flags"] == ["share_scheme"]


def test_kazakh_block_and_building_forms(env):
    assert run(env, "Тест Гарант ТК, 1-корпус, 11 шағын аудан.")["complex_id"] == "T-GUAR"


# ------------------------------------------------------------- транслит и корпуса

@pytest.mark.parametrize("name", ["Batys Park ЖК", "ЖК Батыс парк", "Батыс Парк ЖК", "ЖК «Батыс Парк»"])
def test_transliteration_variants(env, name):
    p = run(env, f"{name}, корпус 1. Продажа по ДДУ.")
    assert p["complex_id"] == "T-BATYS", name


def test_two_buildings_not_merged(env):
    p = run(env, "ЖК Тест Двойной. Продаются квартиры.")
    assert (p["match_status"], p["complex_id"], p["risk"]) == ("insufficient_data", None, "insufficient_data")
    assert "номер корпуса" in p["advice_ru"]


def test_building_selects_record(env):
    assert run(env, "ЖК Тест Двойной, корпус 2. Бронь 100 000 тг.")["risk"] == "red"
    assert run(env, "ЖК Тест Двойной, корпус 1. Продажа по ДДУ.")["risk"] == "green"


def test_record_not_valid_on_date_gives_unknown(env):
    p = run(env, "ЖК Тест Поздний, корпус 1. Продажа по ДДУ.", d="2026-11-27")
    assert p["match_status"] == "matched" and p["risk"] == "insufficient_data"


# ------------------------------------------------------------- советы

def test_advice_has_3_to_5_questions(env):
    for text in ["ЖК Тест Жоқ, корпус 1. Бронь 300 000 тенге.", "ЖК Тест Гарант, корпус 1.", "Новый дом у моря."]:
        p = run(env, text)
        for adv in (p["advice_ru"], p["advice_kk"]):
            assert 3 <= adv.count("?") <= 5, adv
        assert "мошен" not in p["advice_ru"].lower()


# ------------------------------------------------------------- CLI и цитаты на train

def test_cli_check_and_validate(tmp_path):
    out = tmp_path / "pred.jsonl"
    args = ["--listings", str(DATA / "listings_train.jsonl"),
            "--registry", str(DATA / "registry.csv"), str(DATA / "registry_synthetic.csv"),
            "--prices", str(DATA / "market_prices.csv"), str(DATA / "market_prices_synthetic.csv")]
    assert cli_main(["check", *args, "--out", str(out)]) == 0
    assert cli_main(["validate", "--listings", str(DATA / "listings_train.jsonl"), "--predictions", str(out)]) == 0
    preds = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()]
    assert len(preds) == 103


def test_validate_detects_bad_quote(tmp_path):
    l = {"listing_id": "Q", "source": "synthetic", "date": "2026-11-27", "text": "бронь 100 тенге",
         "price_kzt": None, "area_m2": None, "address_raw": None, "district_id": None}
    p = {"listing_id": "Q", "complex_id": None, "match_status": "insufficient_data", "match_confidence": 0,
         "construction_scope": "unknown", "price_kind": "unknown", "flags": ["early_booking"],
         "risk": "insufficient_data", "evidence": [{"flag": "early_booking", "type": "text", "quote": "бронь 200 тенге"}],
         "advice_ru": "a?", "advice_kk": "b?"}
    (tmp_path / "l.jsonl").write_text(json.dumps(l, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "p.jsonl").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
    assert cli_main(["validate", "--listings", str(tmp_path / "l.jsonl"), "--predictions", str(tmp_path / "p.jsonl")]) == 1


def test_building_number_not_taken_from_microdistrict(env):
    p = run(env, "Тест Двойной ЖК 2 корпус 17 мкр бронь 100000тг")
    assert p["complex_id"] == "T-TWO2"
