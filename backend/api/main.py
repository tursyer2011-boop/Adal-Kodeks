"""HTTP API Adal Kodeks (FastAPI). Данные — только файлы в data/, без БД.

Запуск (из backend/):
    py -3.12 -m uvicorn api.main:app --reload --port 8000
Переменные окружения:
    ADAL_DATA      каталог данных (по умолчанию ../data)
    ADAL_REGISTRY  файлы реестра через «;» (по умолчанию все data/registry*.csv)
    ADAL_PRICES    файлы медиан через «;» (по умолчанию все data/market_prices*.csv)
    ADAL_REFRESH   фоновое автообновление реестра из data/sources.csv: 1 (по умолчанию) / 0 — выключено
    ADAL_REFRESH_EVERY  период автообновления, минут (по умолчанию 60)
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import uuid
from datetime import date, datetime
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from adal import media as media_mod
from adal.chat import DISCLAIMER, build_system, clean_history, detect_lang
from adal.claims import extract_claims, read_document
from adal.catalog import load_links
from adal.links import allowed_urls, filter_links
from adal.documents import MAX_BYTES as DOC_MAX_BYTES, TOO_BIG as DOC_TOO_BIG, DocumentError, extract_text
from adal.llm import LLMClient, LLMError
from adal.pipeline import check
from adal.registry import Prices, Registry
from adal.risk import COMPLETED_MESSAGE_RU

from .codex import build_codex

DATA = Path(os.environ.get("ADAL_DATA", Path(__file__).resolve().parents[2] / "data"))
BATCHES = DATA / "batches"
RISK_ORDER = ["red", "yellow", "insufficient_data", "green", "not_applicable"]


def _files(env: str, pattern: str) -> list[Path]:
    if os.environ.get(env):
        return [Path(p) for p in os.environ[env].split(";") if p]
    return sorted(DATA.glob(pattern))


REGISTRY = Registry.load(_files("ADAL_REGISTRY", "registry*.csv"))
# LLM-слой: включён, если в backend/.env есть ключ; ADAL_USE_LLM=0 выключает (тесты, офлайн)
LLM = LLMClient() if os.environ.get("ADAL_USE_LLM", "1") != "0" else None
PRICES = Prices.load(_files("ADAL_PRICES", "market_prices*.csv"))
MEDIA = media_mod.load(DATA / "media_mentions.csv")
# белый список ссылок: source_ref реестра + url из media_mentions.csv
ALLOWED_URLS = allowed_urls((r.source_ref for c in REGISTRY for r in c.records), [m["url"] for m in MEDIA] + [l["url"] for l in load_links(DATA / "developer_links.csv")])

# строки таблицы специалиста: {"listing":…, "prediction":…, "complex_name":…, "developer":…}
STORE: dict[str, dict] = {}

app = FastAPI(title="Adal Kodeks API", version="0.1.0",
              description="Приоритет проверки объявлений о продаже квартир в новостройках Актау")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _row(listing: dict, pred: dict) -> dict:
    cx = REGISTRY.get(pred["complex_id"]) if pred["complex_id"] else None
    return {"listing": listing, "prediction": pred,
            "complex_name": cx.display_name if cx else None,
            "developer": cx.developer if cx and cx.developer else None}


def _load_store() -> None:
    files = sorted(BATCHES.glob("*.jsonl")) if BATCHES.exists() else []
    if files:
        for f in files:
            for line in f.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    STORE[r["listing"]["listing_id"]] = _row(r["listing"], r["prediction"])
        return
    # пока не загружен свой файл: реальные объявления (оценочная выборка) + синтетическая валидация
    for name in ("listings_real.jsonl", "listings_val.jsonl"):
        demo = DATA / name
        if not demo.exists():
            continue
        for line in demo.read_text(encoding="utf-8").splitlines():
            if line.strip():
                l = json.loads(line)
                pred, _ = check(l, REGISTRY, PRICES)
                STORE[l["listing_id"]] = _row(l, pred)


_load_store()


# ------------------------------------------------------------------ модели

class CheckRequest(BaseModel):
    text: str = Field(min_length=1, description="Текст объявления")
    price_kzt: float | None = Field(None, gt=0)
    area_m2: float | None = Field(None, gt=0)
    address: str | None = None
    district_id: str | None = None
    date: str | None = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    listing_id: str | None = None


# ------------------------------------------------------------------ эндпоинты

@app.get("/health")
def health() -> dict:
    return {"status": "ok", "llm_enabled": bool(LLM and LLM.enabled),
            "registry_objects": len(REGISTRY.complexes), "price_rows": len(PRICES.rows),
            "specialist_rows": len(STORE)}


def _missing_ui(pred: dict, ctx) -> list[str]:
    """Недостающие сведения для экрана покупателя (ключи совпадают с frontend MissingKey)."""
    out = list(ctx.missing)
    if pred["match_status"] == "matched" and pred["construction_scope"] != "completed"             and ctx.basis_status not in ("permit", "guarantee", "confirmed_absent"):
        out.append("basis_document")
    return out


@app.post("/check")
def check_listing(req: CheckRequest) -> dict:
    listing = {
        "listing_id": req.listing_id or f"web-{uuid.uuid4().hex[:8]}",
        "source": "web",
        "date": req.date or date.today().isoformat(),
        "text": req.text,
        "price_kzt": req.price_kzt,
        "area_m2": req.area_m2,
        "address_raw": req.address,
        "district_id": req.district_id,
    }
    pred, ctx = check(listing, REGISTRY, PRICES, llm=LLM)
    cx = ctx.complex
    return {
        "prediction": pred,
        "codex": build_codex(pred, ctx, listing),
        "object": None if not cx else {
            "complex_id": cx.complex_id, "name": cx.display_name, "developer": cx.developer or None,
            "construction_status": ctx.construction_status, "basis_status": ctx.basis_status,
            "source_ref": ctx.record.source_ref if ctx.record else None,
            "valid_from": ctx.record.valid_from if ctx.record else None,
            "valid_to": ctx.record.valid_to if ctx.record else None,
            "synthetic": cx.synthetic,
        },
        "missing": ctx.missing,
        "llm_flags": ctx.llm_flags,
        "llm_called": ctx.llm_called,
        "llm_suggestions": ctx.llm_suggestions,
        "missing_ui": _missing_ui(pred, ctx),
        "price": None if not ctx.median else {"district_id": ctx.district_id, "month": ctx.month,
                                              "median_kzt_m2": ctx.median},
        "message": COMPLETED_MESSAGE_RU if pred["construction_scope"] == "completed" else None,
        "listing": listing,
        "registry_date": registry_date(),
        "checked_at": _checked_at(ctx.record.source_ref) if ctx.record else None,
        "media": media_mod.for_complex(MEDIA, pred["complex_id"]),
    }


@app.post("/batch")
async def batch(file: UploadFile = File(..., description="JSONL в формате listings_*.jsonl (ТЗ 5.1)")) -> dict:
    raw = (await file.read()).decode("utf-8-sig")
    rows, errors = [], []
    for n, line in enumerate(raw.splitlines(), 1):
        if not line.strip():
            continue
        try:
            l = json.loads(line)
            for k in ("listing_id", "date", "text"):
                if not l.get(k):
                    raise ValueError(f"нет поля {k}")
            l.setdefault("source", "upload")
            for k in ("price_kzt", "area_m2", "address_raw", "district_id"):
                l.setdefault(k, None)
        except (json.JSONDecodeError, ValueError) as e:
            errors.append(f"строка {n}: {e}")
            continue
        pred, _ = check(l, REGISTRY, PRICES, llm=LLM)
        rows.append({"listing": l, "prediction": pred})
    if not rows:
        raise HTTPException(400, {"message": "нет корректных строк", "errors": errors[:50]})

    BATCHES.mkdir(parents=True, exist_ok=True)
    out = BATCHES / f"batch-{datetime.now().strftime('%Y%m%d-%H%M%S')}.jsonl"
    with out.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    if not any(k.startswith("batch-") for k in [p.name for p in BATCHES.glob("*.jsonl") if p != out]):
        STORE.clear()  # первая собственная загрузка заменяет демо-набор
    for r in rows:
        STORE[r["listing"]["listing_id"]] = _row(r["listing"], r["prediction"])

    counts = {k: 0 for k in RISK_ORDER}
    for r in rows:
        counts[r["prediction"]["risk"]] += 1
    return {"processed": len(rows), "errors": errors[:50], "risk_counts": counts, "saved_to": out.name,
            "predictions": [r["prediction"] for r in rows]}


def _filtered_rows(date_: str | None, q: str | None, all_dates: bool) -> tuple[list[dict], list[str], str | None]:
    rows = list(STORE.values())
    dates = sorted({r["listing"]["date"] for r in rows})
    day = date_ or (dates[-1] if dates else None)
    if not all_dates and day:
        rows = [r for r in rows if r["listing"]["date"] == day]
    if q:
        ql = q.lower()
        rows = [r for r in rows if any(ql in (s or "").lower() for s in
                                       (r["complex_name"], r["developer"], r["listing"]["text"], r["listing"].get("address_raw")))]
    rows.sort(key=lambda r: (RISK_ORDER.index(r["prediction"]["risk"]), r["listing"]["listing_id"]))
    return rows, dates, day


@app.get("/specialist/export.xlsx")
def specialist_export(date_: str | None = Query(None, alias="date"), q: str | None = None, all_dates: bool = False,
                      group_by_developer: bool = False):
    """Excel для специалиста: русские заголовки, перенос текста, заморозка заголовка, автофильтр, даты ДД.ММ.ГГГГ,
    второй лист «Доказательства»."""
    from fastapi.responses import Response

    from .export import build_workbook

    rows, _, day = _filtered_rows(date_, q, all_dates)
    if group_by_developer:
        rows.sort(key=lambda r: ((r["developer"] or "яяя"), RISK_ORDER.index(r["prediction"]["risk"])))
    data = build_workbook(rows)
    name = f"adal-kodeks-{'vse-daty' if all_dates or not day else day}.xlsx"
    return Response(content=data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', "Access-Control-Expose-Headers": "Content-Disposition"})


def _quote(pred: dict) -> str | None:
    return next((e["quote"] for e in pred["evidence"] if e["type"] == "text"), None)


@app.get("/specialist")
def specialist(date_: str | None = Query(None, alias="date", description="YYYY-MM-DD; по умолчанию последняя дата"),
               group_by_developer: bool = False, q: str | None = None, all_dates: bool = False) -> dict:
    rows = list(STORE.values())
    dates = sorted({r["listing"]["date"] for r in rows})
    day = date_ or (dates[-1] if dates else None)
    if not all_dates and day:
        rows = [r for r in rows if r["listing"]["date"] == day]
    if q:
        ql = q.lower()
        rows = [r for r in rows if any(ql in (s or "").lower() for s in
                                       (r["complex_name"], r["developer"], r["listing"]["text"], r["listing"].get("address_raw")))]
    rows.sort(key=lambda r: (RISK_ORDER.index(r["prediction"]["risk"]), r["listing"]["listing_id"]))
    table = [{
        "listing_id": r["listing"]["listing_id"],
        "risk": r["prediction"]["risk"],
        "complex_id": r["prediction"]["complex_id"],
        "complex_name": r["complex_name"],
        "developer": r["developer"],
        "flags": r["prediction"]["flags"],
        "quote": _quote(r["prediction"]),
        "date": r["listing"]["date"],
        "text": r["listing"]["text"],
        "listing": r["listing"],
        "prediction": r["prediction"],
        "match_status": r["prediction"]["match_status"],
    } for r in rows]
    result: dict = {"date": None if all_dates else day, "available_dates": dates, "count": len(table), "rows": table}
    if group_by_developer:
        groups: dict[str, list] = {}
        for t in table:
            groups.setdefault(t["developer"] or "Застройщик не определён", []).append(t)
        result["groups"] = [{"developer": k, "count": len(v), "rows": v} for k, v in groups.items()]
    return result


_ACCESS = re.compile(r"(?:обращени\w*|поиск|synthetic,)\s*(\d{4}-\d{2}-\d{2})")


@app.get("/registry")
def registry(include_synthetic: bool = True) -> dict:
    today = date.today().isoformat()
    items = []
    for c in REGISTRY:
        if c.synthetic and not include_synthetic:
            continue
        rec = c.record_at(today) or (c.records[-1] if c.records else None)
        m = _ACCESS.search(rec.source_ref) if rec else None
        items.append({
            "complex_id": c.complex_id, "name": c.display_name, "names": c.names,
            "developer": c.developer or None,
            "construction_status": rec.construction_status if rec else "unknown",
            "basis_status": rec.basis_status if rec else "unknown",
            "valid_from": rec.valid_from if rec else None, "valid_to": rec.valid_to if rec else None,
            "source_ref": rec.source_ref if rec else None,
            "address": (rec.raw.get("address") or None) if rec else None,
            "checked_at": m.group(1) if m else None,
            "periods": len(c.records), "synthetic": c.synthetic,
        })
    return {"count": len(items), "items": items}


def _examples() -> list[dict]:
    """Примеры для кнопки «Пример»: DEMO-01 и по одному объявлению каждого уровня риска (RU и KK)."""
    out, seen = [], set()
    for split in ("train", "val"):
        lp, gp = DATA / f"listings_{split}.jsonl", DATA / f"labels_{split}.jsonl"
        if not lp.exists() or not gp.exists():
            continue
        gold = {json.loads(x)["listing_id"]: json.loads(x) for x in gp.read_text(encoding="utf-8").splitlines() if x.strip()}
        for line in lp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            l = json.loads(line)
            g = gold.get(l["listing_id"])
            if not g:
                continue
            key = "demo" if l["listing_id"] == "DEMO-01" else (g["risk"], g["lang"] if g["lang"] != "mixed" else "kk")
            if key in seen:
                continue
            seen.add(key)
            demo = l["listing_id"] == "DEMO-01"
            rank = ["green", "yellow", "insufficient_data", "not_applicable", "red"].index(g["risk"])
            out.append(((0, 0) if demo else (1 + (g["lang"] != "ru"), rank), l))
    return [l for _, l in sorted(out, key=lambda t: t[0])]


EXAMPLES = _examples()


@app.get("/examples")
def examples() -> dict:
    return {"count": len(EXAMPLES), "items": EXAMPLES}


@app.get("/metrics")
def metrics() -> dict:
    p = DATA / "metrics.json"
    if not p.exists():
        raise HTTPException(404, "metrics.json ещё не посчитан: py -3.12 -m adal.eval")
    return json.loads(p.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ дата реестра, заявления, документ, чат

_ACCESS_ANY = re.compile(r"(?:обращени\w*|поиск)\s*(\d{4}-\d{2}-\d{2})")


def _checked_at(source_ref: str | None) -> str | None:
    m = _ACCESS_ANY.search(source_ref or "")
    return m.group(1) if m else None


def registry_date() -> str | None:
    """Самая поздняя дата обращения к источникам реальных (не синтетических) записей реестра."""
    dates = [d for c in REGISTRY if not c.synthetic for r in c.records if (d := _checked_at(r.source_ref))]
    return max(dates) if dates else None


class ClaimsRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000, description="Ответ продавца")


@app.post("/claims")
def claims(req: ClaimsRequest) -> dict:
    """Заявления продавца с точной цитатой. Всегда status = claimed: basis_status и Кодекс не меняются."""
    return {"claims": [c.as_dict() for c in extract_claims(req.text)],
            "note": "Заявлено продавцом, не подтверждено. Чем подтверждено?"}


@app.post("/document")
async def document(request: Request, filename: str = Query(..., min_length=1, max_length=255),
                   allow_llm: bool = False) -> dict:
    """ДЕМО-проверка документа. Тело запроса — сами байты файла (application/octet-stream), имя — в ?filename=.
    Файл читается потоком в память с лимитом 5 МБ и на диск не пишется (multipart сбрасывает файлы > 1 МБ во временный файл)."""
    try:
        declared = int(request.headers.get("content-length") or 0)
    except ValueError:
        declared = 0
    if declared > DOC_MAX_BYTES:
        raise HTTPException(413, {"message": DOC_TOO_BIG})
    buf = bytearray()
    async for chunk in request.stream():
        buf.extend(chunk)
        if len(buf) > DOC_MAX_BYTES:
            raise HTTPException(413, {"message": DOC_TOO_BIG})
    data = bytes(buf)
    del buf
    try:
        text = extract_text(filename, data)
    except DocumentError as e:
        raise HTTPException(400, {"message": str(e)}) from None
    del data
    out = read_document(text)
    out["llm_used"] = False
    if allow_llm and LLM and LLM.enabled:
        known = {s["flag"] for s in out["schemes"]}
        for f in LLM.extract_schemes(text[:6000]):
            if f.flag not in known:
                out["schemes"].append({"flag": f.flag, "quote": f.quote, "ai": True})
        out["llm_used"] = True
    out["chars"] = len(text)
    out["text"] = text[:20000]
    out["note"] = "Подлинность документа система проверить не может, только прочитать текст."
    return out


# ------------------------------------------------------------------ автообновление реестра

from adal import refresh as refresh_mod  # noqa: E402

REFRESH_LOCK = threading.Lock()
REFRESH_INFO: dict = {"running": False, "last_error": None}


def _reload_registry() -> None:
    global REGISTRY, MEDIA, ALLOWED_URLS
    REGISTRY = Registry.load(_files("ADAL_REGISTRY", "registry*.csv"))
    MEDIA = media_mod.load(DATA / "media_mentions.csv")
    ALLOWED_URLS = allowed_urls((r.source_ref for c in REGISTRY for r in c.records), [m["url"] for m in MEDIA] + [l["url"] for l in load_links(DATA / "developer_links.csv")])


def run_refresh() -> dict:
    if not REFRESH_LOCK.acquire(blocking=False):
        raise HTTPException(409, {"message": "сверка уже идёт"})
    REFRESH_INFO["running"] = True
    try:
        summary = refresh_mod.run_once(DATA, REGISTRY, llm=LLM)
        _reload_registry()
        REFRESH_INFO["last_error"] = None
        return summary
    except Exception as e:  # noqa: BLE001 — фоновая задача не должна ронять API
        REFRESH_INFO["last_error"] = type(e).__name__
        raise
    finally:
        REFRESH_INFO["running"] = False
        REFRESH_LOCK.release()


def _refresh_loop(every_min: float) -> None:
    time.sleep(15)  # не мешаем запуску API
    while True:
        try:
            run_refresh()
        except Exception:  # noqa: BLE001
            pass
        time.sleep(max(every_min, 1) * 60)


if os.environ.get("ADAL_REFRESH", "1") != "0" and (DATA / "sources.csv").exists():
    threading.Thread(target=_refresh_loop, args=(float(os.environ.get("ADAL_REFRESH_EVERY", "60")),), daemon=True).start()


@app.get("/refresh/status")
def refresh_status() -> dict:
    st = refresh_mod.Store(DATA)
    state = st.read_state()
    sources = st.read_sources() if st.sources.exists() else []
    log = st.read_jsonl(st.log)
    rolled = {e["of"] for e in log if e.get("type") == "rollback"}
    for e in log:
        if e.get("type") == "auto_update":
            e["rolled_back"] = e["id"] in rolled
    return {"last_run": state.get("last_run"), "last_summary": state.get("last_summary"), "running": REFRESH_INFO["running"],
            "last_error": REFRESH_INFO["last_error"], "sources": sources,
            "log": list(reversed(log))[:200], "suggestions": list(reversed(st.read_jsonl(st.sugg)))[:200],
            "registry_date": registry_date()}


@app.post("/refresh/run")
def refresh_run() -> dict:
    return {"summary": run_refresh()}


@app.post("/refresh/rollback/{log_id}")
def refresh_rollback(log_id: str) -> dict:
    if not refresh_mod.Store(DATA).rollback(log_id):
        raise HTTPException(404, {"message": "автообновление не найдено или уже откачено"})
    _reload_registry()
    return {"ok": True}


# ------------------------------------------------------------------ заявки на добавление ЖК и каталог

from adal import catalog as catalog_mod  # noqa: E402

REQUESTS = catalog_mod.Requests(DATA)


class RequestIn(BaseModel):
    name: str = Field(min_length=2, max_length=200, description="Название ЖК, как в объявлении")
    address: str | None = Field(None, max_length=300)
    developer: str | None = Field(None, max_length=200)
    comment: str | None = Field(None, max_length=500)


@app.post("/requests")
def create_request(req: RequestIn) -> dict:
    """Заявка «Запросить добавление ЖК». Персональные данные вырезаются, текст объявления не хранится."""
    return REQUESTS.create(req.name, req.address or "", req.developer or "", req.comment or "")


@app.get("/requests")
def list_requests() -> dict:
    rows = list(reversed(REQUESTS.all()))
    return {"count": len(rows), "items": rows}


class AddToRegistry(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    developer: str = Field("", max_length=200)
    address: str = Field("", max_length=300)
    source_url: str = Field(pattern=r"^https?://\S+$", max_length=500, description="ссылка на источник")
    accessed: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$", description="дата обращения к источнику")


@app.post("/requests/{req_id}/add")
def add_request_to_registry(req_id: str, body: AddToRegistry) -> dict:
    """Специалист добавляет ЖК в реестр (data/registry_added.csv): статусы unknown, source_ref с датой обращения."""
    try:
        row = REQUESTS.add_to_registry(req_id, body.name, body.developer, body.address, body.source_url, body.accessed)
    except KeyError:
        raise HTTPException(404, {"message": "заявка не найдена"}) from None
    except ValueError as e:
        raise HTTPException(409, {"message": str(e)}) from None
    _reload_registry()
    return row


def _developer_links() -> list[dict]:
    return catalog_mod.load_links(DATA / "developer_links.csv")


@app.get("/catalog")
def catalog() -> dict:
    """Каталог ЖК реестра (без учебных синтетических): статусы на сегодня, источник, число объявлений в выборке, ссылки застройщика."""
    today = date.today().isoformat()
    counts: dict[str, int] = {}
    for r in STORE.values():
        cid = r["prediction"].get("complex_id")
        if cid:
            counts[cid] = counts.get(cid, 0) + 1
    links = _developer_links()
    items = []
    for c in REGISTRY:
        if c.synthetic:
            continue
        rec = c.record_at(today) or (c.records[-1] if c.records else None)
        items.append({
            "complex_id": c.complex_id, "name": c.display_name, "developer": c.developer or None,
            "address": (rec.raw.get("address") or None) if rec else None,
            "construction_status": rec.construction_status if rec else "unknown",
            "basis_status": rec.basis_status if rec else "unknown",
            "valid_from": rec.valid_from if rec else None,
            "source_ref": rec.source_ref if rec else None,
            "checked_at": _checked_at(rec.source_ref) if rec else None,
            "listings": counts.get(c.complex_id, 0),
            "links": [l for l in links if l["complex_id"] == c.complex_id],
            "added_by_request": bool(rec and rec.document_ref.startswith("request:")),
        })
    items.sort(key=lambda i: i["name"].lower())
    return {"count": len(items), "items": items, "registry_date": registry_date()}


@app.get("/media")
def media(complex_id: str | None = None) -> dict:
    items = media_mod.for_complex(MEDIA, complex_id) if complex_id else MEDIA
    items = [m for m in items if filter_links(m["url"], ALLOWED_URLS)[1] == []]
    return {"count": len(items), "items": items}


class ChatRequest(BaseModel):
    messages: list[dict] = Field(min_length=1)
    context: dict = Field(default_factory=dict)


@app.post("/chat")
def chat(req: ChatRequest) -> dict:
    history = clean_history(req.messages)
    if not history or history[-1]["role"] != "user":
        raise HTTPException(400, {"message": "последнее сообщение должно быть от пользователя"})
    last = history[-1]["content"]
    lang = detect_lang(last)
    new_claims = [c.as_dict() for c in extract_claims(last)]
    ctx = dict(req.context)
    cid = (ctx.get("prediction") or {}).get("complex_id")
    if cid:  # запись реестра и СМИ берём с сервера, а не со слов клиента
        cx = REGISTRY.get(cid)
        if cx:
            rec = cx.records[-1] if cx.records else None
            ctx["registry"] = {"complex_id": cid, "name": cx.display_name, "developer": cx.developer or None,
                               "construction_status": rec.construction_status if rec else "unknown",
                               "basis_status": rec.basis_status if rec else "unknown",
                               "source_ref": rec.source_ref if rec else None}
        ctx["media"] = media_mod.for_complex(MEDIA, cid)
    ctx["claims_last_message"] = new_claims
    if not (LLM and LLM.enabled):
        raise HTTPException(503, {"message": "Чат Adal AI недоступен: ИИ-слой не настроен на сервере.", "lang": lang})
    try:
        reply = LLM.chat_lang(build_system(ctx, lang), history, lang) if hasattr(LLM, "chat_lang") else LLM.chat(build_system(ctx, lang), history)
    except LLMError as e:
        raise HTTPException(503, {"message": f"Чат Adal AI временно недоступен: {e}. Попробуйте позже.", "lang": lang}) from None
    reply, removed = filter_links(reply, ALLOWED_URLS)
    return {"reply": reply, "lang": lang, "claims": new_claims, "disclaimer": DISCLAIMER[lang],
            "removed_links": removed}
