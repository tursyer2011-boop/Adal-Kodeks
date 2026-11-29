"""LLM-слой без сети: разбор ответа, отбраковка, интеграция с пайплайном, выключение без ключа."""

from __future__ import annotations

from pathlib import Path

from adal.extract import TextFlag
from adal.llm import LLMClient, Settings, parse_response
from adal.pipeline import check
from adal.registry import Prices, Registry

DATA = Path(__file__).resolve().parents[2] / "data"
TEXT = "ЖК Демо Жұлдыз, корпус 1. Чтобы квартиру не отдали другим, оставьте менеджеру символическую сумму."


def test_valid_json_with_exact_quote_is_accepted():
    flags, rejected = parse_response('{"flags": [{"flag": "early_booking", "quote": "оставьте менеджеру символическую сумму"}]}', TEXT)
    assert [f.flag for f in flags] == ["early_booking"] and rejected == 0


def test_json_inside_code_fence_is_parsed():
    content = '```json\n{"flags": [{"flag": "early_booking", "quote": "символическую сумму"}]}\n```'
    assert [f.quote for f in parse_response(content, TEXT)[0]] == ["символическую сумму"]


def test_quote_not_substring_is_rejected():
    flags, rejected = parse_response('{"flags": [{"flag": "early_booking", "quote": "внесите бронь 100 тысяч"}]}', TEXT)
    assert flags == [] and rejected == 1


def test_invalid_json_and_unknown_flag_are_rejected():
    assert parse_response("не JSON", TEXT) == ([], 1)
    flags, rejected = parse_response('{"flags": [{"flag": "no_permit", "quote": "символическую сумму"}]}', TEXT)
    assert flags == [] and rejected == 1


def test_negation_and_warning_quotes_are_rejected():
    t = "ЖК Тест. Мы не берём предоплату. Осторожно: соинвесторство через ТОО незаконно."
    content = ('{"flags": [{"flag": "early_booking", "quote": "Мы не берём предоплату"},'
               ' {"flag": "share_scheme", "quote": "соинвесторство через ТОО"}]}')
    flags, rejected = parse_response(content, t)
    assert flags == [] and rejected == 2


def test_disabled_without_key(tmp_path):
    s = Settings.load(tmp_path / "missing.env")
    if not s.api_key:  # переменные окружения могут задать ключ на машине разработчика
        assert LLMClient(s).enabled is False
        assert LLMClient(s).extract_schemes(TEXT) == []


class FakeLLM:
    enabled = True

    def __init__(self, result):
        self.result = result
        self.calls = 0

    def extract_schemes(self, text):
        self.calls += 1
        return self.result


def _env():
    return (Registry.load([DATA / "registry.csv", DATA / "registry_synthetic.csv"]),
            Prices.load([DATA / "market_prices_synthetic.csv"]))


def _listing(text):
    return {"listing_id": "L", "source": "synthetic", "date": "2026-11-20", "text": text, "price_kzt": None,
            "area_m2": None, "address_raw": None, "district_id": None}


def test_llm_adds_flag_and_rules_compute_risk():
    reg, pr = _env()
    fake = FakeLLM([TextFlag("early_booking", "символическую сумму")])
    p, ctx = check(_listing(TEXT), reg, pr, llm=fake)
    assert fake.calls == 1 and ctx.llm_flags == ["early_booking"]
    assert p["risk"] == "red" and {"flag": "early_booking", "type": "text", "quote": "символическую сумму"} in p["evidence"]


def test_llm_not_called_when_rules_found_scheme():
    reg, pr = _env()
    fake = FakeLLM([TextFlag("share_scheme", "корпус 1")])
    p, _ = check(_listing("ЖК Демо Жұлдыз, корпус 1. Бронь 200 000 тенге."), reg, pr, llm=fake)
    assert fake.calls == 0 and "share_scheme" not in p["flags"]


def test_llm_error_does_not_break_check():
    reg, pr = _env()
    client = LLMClient(Settings(base_url="http://127.0.0.1:9/v1", api_key="test", model="m", timeout=1))
    p, _ = check(_listing(TEXT), reg, pr, llm=client)
    assert p["risk"] == "yellow" and client.stats.errors == 1
