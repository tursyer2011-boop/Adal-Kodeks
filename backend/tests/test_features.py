"""Заявления продавца, демо-проверка документа, чат Adal AI, СМИ."""

from __future__ import annotations

import importlib
import io
import shutil
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from adal.chat import build_system, detect_lang
from adal.claims import extract_claims
from adal.documents import DocumentError, extract_text

DATA = Path(__file__).resolve().parents[2] / "data"


@pytest.fixture(scope="module")
def env(tmp_path_factory):
    d = tmp_path_factory.mktemp("data")
    for name in ("registry.csv", "registry_synthetic.csv", "market_prices.csv", "market_prices_synthetic.csv",
                 "listings_val.jsonl", "labels_val.jsonl", "listings_train.jsonl", "labels_train.jsonl",
                 "media_mentions.csv"):
        shutil.copy(DATA / name, d / name)
    mp = pytest.MonkeyPatch()
    mp.setenv("ADAL_DATA", str(d))
    mp.setenv("ADAL_USE_LLM", "0")
    mp.setenv("ADAL_REFRESH", "0")
    import api.main as m
    importlib.reload(m)
    yield TestClient(m.app), d, m
    mp.undo()


TEXT = "ЖК Демо, корпус 1: бронь за 500 000 тенге"


# ------------------------------------------------------------ заявления продавца

def test_claims_extract_with_exact_quote():
    t = "Да, есть разрешение на привлечение денег дольщиков № KZ12345 от 12.03.2025. Оплата только по ДДУ."
    cl = extract_claims(t)
    kinds = {c.kind for c in cl}
    assert {"permit", "ddu_only"} <= kinds
    permit = next(c for c in cl if c.kind == "permit")
    assert permit.number == "KZ12345" and permit.date == "12.03.2025"
    assert all(c.quote in t and c.status == "claimed" for c in cl)


def test_claims_negation_is_not_claim():
    assert extract_claims("Разрешения пока нет, но скоро будет.") == []


def test_claim_does_not_change_status(env):
    client, _, _ = env
    before = client.post("/check", json={"text": TEXT, "date": "2026-11-27", "listing_id": "T-1"}).json()
    r = client.post("/claims", json={"text": "У нас есть разрешение № 1/2025 от 01.01.2025, гарантия Единого оператора."}).json()
    assert r["claims"] and all(c["status"] == "claimed" for c in r["claims"])
    after = client.post("/check", json={"text": TEXT, "date": "2026-11-27", "listing_id": "T-1"}).json()
    assert before["prediction"] == after["prediction"]
    assert before["object"]["basis_status"] == after["object"]["basis_status"]
    assert before["codex"] == after["codex"]


def test_check_has_registry_date_and_media(env):
    client, _, _ = env
    b = client.post("/check", json={"text": TEXT, "date": "2026-11-27"}).json()
    assert b["registry_date"] and len(b["registry_date"]) == 10
    assert b["media"] == []  # строка-образец «ПРИМЕР…» не загружается


# ------------------------------------------------------------ документ

def _docx(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", f'<w:document><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>')
    return buf.getvalue()


def test_document_text_formats():
    assert "договор" in extract_text("a.txt", "Предварительный договор".encode("cp1251"))
    assert "Разрешение № 5" in extract_text("a.docx", _docx("Разрешение № 5 от 01.02.2025"))
    with pytest.raises(DocumentError):
        extract_text("a.jpg", b"123")
    with pytest.raises(DocumentError):
        extract_text("a.txt", b"x" * (5 * 1024 * 1024 + 1))
    assert extract_text("a.txt", b"x" * (2 * 1024 * 1024)) == "x" * (2 * 1024 * 1024)  # 2 МБ проходит


def test_document_not_saved(env, tmp_path):
    client, data_dir, _ = env
    before = sorted(p.relative_to(data_dir) for p in data_dir.rglob("*"))
    body = "Разрешение № 77/2025 от 01.02.2025. Предварительный договор, рассрочка от застройщика."
    r = client.post("/document?filename=doc.txt", content=body.encode("utf-8"),
                    headers={"Content-Type": "application/octet-stream"})
    assert r.status_code == 200
    j = r.json()
    assert {s["flag"] for s in j["schemes"]} >= {"preliminary_contract", "direct_installment"}
    permit = next(c for c in j["claims"] if c["kind"] == "permit")
    assert permit["number"] == "77/2025" and permit["status"] == "claimed"
    assert j["llm_used"] is False  # без галочки текст в ИИ-слой не уходит
    after = sorted(p.relative_to(data_dir) for p in data_dir.rglob("*"))
    assert before == after


def test_document_bad_type(env):
    client, _, _ = env
    r = client.post("/document?filename=x.exe", content=b"MZ", headers={"Content-Type": "application/octet-stream"})
    assert r.status_code == 400


def test_document_limit_5mb(env):
    client, _, _ = env
    big = b"a" * (5 * 1024 * 1024 + 10)
    r = client.post("/document?filename=big.txt", content=big, headers={"Content-Type": "application/octet-stream"})
    assert r.status_code == 413
    assert "5 МБ" in r.json()["detail"]["message"]
    ok = client.post("/document?filename=ok.txt", content="Предварительный договор. ".encode() * 1000,
                     headers={"Content-Type": "application/octet-stream"})
    assert ok.status_code == 200 and ok.json()["chars"] > 1000


# ------------------------------------------------------------ чат

def test_detect_lang_switch():
    assert detect_lang("Рұқсат бар ма?") == "kk"
    assert detect_lang("Есть разрешение?") == "ru"
    assert detect_lang("Is there a permit?") == "en"
    assert "казахском" in build_system({}, "kk") and "английском" in build_system({}, "en")


def test_chat_without_llm_gives_clear_error(env):
    client, _, _ = env
    r = client.post("/chat", json={"messages": [{"role": "user", "content": "Is there a permit?"}]})
    assert r.status_code == 503
    assert "недоступен" in r.json()["detail"]["message"] and r.json()["detail"]["lang"] == "en"


def test_chat_language_follows_last_message(env, monkeypatch):
    client, _, m = env
    seen = {}

    class Fake:
        enabled = True

        def chat(self, system, history):
            seen["system"] = system
            return "ok"

    monkeypatch.setattr(m, "LLM", Fake())
    msgs = [{"role": "user", "content": "Есть разрешение?"}, {"role": "assistant", "content": "…"},
            {"role": "user", "content": "Рұқсат бар деп айтты, рұқсат бар ма?"}]
    r = client.post("/chat", json={"messages": msgs, "context": {"prediction": {"complex_id": None}}}).json()
    assert r["lang"] == "kk" and "казахском" in seen["system"]
    assert r["claims"] and r["claims"][0]["status"] == "claimed"  # слова собеседника — только заявление


# ------------------------------------------------------------ ссылки только из проверенных файлов

def test_links_only_from_files():
    from adal.links import REMOVED, allowed_urls, filter_links
    allowed = allowed_urls(["https://www.gov.kz/x/876286?lang=ru (обращение 2026-11-28)"], ["https://news.example/a"])
    text = "См. https://www.gov.kz/x/876286?lang=ru и https://fake.example/new-url. Ещё https://news.example/a."
    out, removed = filter_links(text, allowed)
    assert "https://www.gov.kz/x/876286?lang=ru" in out and "https://news.example/a" in out
    assert "fake.example" not in out and REMOVED in out
    assert removed == ["https://fake.example/new-url"]


def test_chat_strips_invented_links(env, monkeypatch):
    client, _, m = env
    real = next(r.source_ref for c in m.REGISTRY for r in c.records if r.source_ref.startswith("http")).split()[0]

    class Fake:
        enabled = True

        def chat(self, system, history):
            return f"Источник: {real}. Ещё есть статья https://invented.example/zhk-news"

    monkeypatch.setattr(m, "LLM", Fake())
    r = client.post("/chat", json={"messages": [{"role": "user", "content": "Есть разрешение?"}]}).json()
    assert real in r["reply"] and "invented.example" not in r["reply"]
    assert r["removed_links"] == ["https://invented.example/zhk-news"]
