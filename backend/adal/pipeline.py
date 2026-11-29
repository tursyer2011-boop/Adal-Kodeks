"""Проверка одного объявления: сопоставление -> признаки -> риск -> evidence -> советы."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date as _date

from .advice import build_advice
from .extract import developer_differs, developer_in_text, extract_schemes
from .matcher import MatchResult, match
from .normalize import mkr_of
from .price import is_anomaly, price_kind
from .registry import Complex, Prices, Record, Registry
from .risk import construction_scope, risk_level

FLAG_ORDER = ["no_permit", "unknown_object", "preliminary_contract", "early_booking", "direct_installment",
              "share_scheme", "developer_mismatch", "price_anomaly", "completed"]


@dataclass
class CheckContext:
    """Внутренние данные проверки (для API и Кодекса), в выход ТЗ не входят."""

    match: MatchResult
    complex: Complex | None
    record: Record | None
    construction_status: str
    basis_status: str
    median: int | None
    district_id: str | None
    month: str
    missing: list[str] = field(default_factory=list)
    llm_flags: list[str] = field(default_factory=list)   # флаги, добавленные LLM-слоем
    llm_called: bool = False
    llm_suggestions: list[dict] = field(default_factory=list)  # кандидаты ИИ без подтверждения проверяющей модели


def district_of(listing: dict) -> str | None:
    if listing.get("district_id"):
        return listing["district_id"]
    m = mkr_of(listing.get("address_raw")) or mkr_of(listing.get("text", ""))
    return f"aktau-{m}" if m else None


def check(listing: dict, registry: Registry, prices: Prices, lookup_date: str | None = None,
          llm=None) -> tuple[dict, CheckContext]:
    """llm — необязательный adal.llm.LLMClient; вызывается, только если правила не нашли схем оплаты."""
    text: str = listing["text"]
    d: str = listing.get("date") or _date.today().isoformat()
    month = d[:7]
    lookup_date = lookup_date or _date.today().isoformat()

    m = match(text, listing.get("address_raw"), registry)
    cx = m.complex
    rec = cx.record_at(d) if cx else None
    cstatus = rec.construction_status if rec else "unknown"
    basis = rec.basis_status if rec else "unknown"

    flags: list[str] = []
    evidence: list[dict] = []
    llm_flags: list[str] = []
    llm_called = False
    llm_suggestions: list[dict] = []

    # объект
    if m.status == "not_found":
        flags.append("unknown_object")
        evidence.append({"flag": "unknown_object", "type": "lookup", "keys": {k: v for k, v in m.lookup_keys.items() if v},
                         "match_status": "not_found", "registry_date": lookup_date})
    if m.status == "matched" and rec:
        if cstatus == "completed":
            flags.append("completed")
            evidence.append({"flag": "completed", "type": "registry", "complex_id": cx.complex_id,
                             "source_ref": rec.source_ref, "field": "construction_status", "value": "completed"})
        if basis == "confirmed_absent" and rec.source_ref:
            flags.append("no_permit")
            evidence.append({"flag": "no_permit", "type": "registry", "complex_id": cx.complex_id,
                             "source_ref": rec.source_ref, "field": "basis_status", "value": "confirmed_absent"})

    # схемы оплаты — только до ввода дома; при нехватке реестровых данных сохраняются
    if not (m.status == "matched" and cstatus == "completed"):
        found = extract_schemes(text)
        if not found and llm is not None and llm.enabled:
            found = llm.extract_schemes(text)
            if getattr(llm, "has_verifier", False):  # две модели: флаг принимается, только если подтвердила и проверяющая
                ok, rejected = [], []
                for tf in found:
                    (ok if llm.verify(text, f"Продавец сам предлагает схему {tf.flag}: «{tf.quote}»") else rejected).append(tf)
                llm_suggestions = [{"flag": tf.flag, "quote": tf.quote, "reason": "проверяющая модель не подтвердила"} for tf in rejected]
                found = ok
            llm_flags = [tf.flag for tf in found]
            llm_called = True
        for tf in found:
            flags.append(tf.flag)
            evidence.append({"flag": tf.flag, "type": "text", "quote": tf.quote})

    # другой застройщик
    if m.status == "matched" and rec:
        named = developer_in_text(text)
        reg_dev = rec.developer or cx.developer
        if named and developer_differs(named[0], reg_dev):
            flags.append("developer_mismatch")
            evidence.append({"flag": "developer_mismatch", "type": "registry", "complex_id": cx.complex_id,
                             "source_ref": rec.source_ref, "field": "developer", "value": reg_dev})
            evidence.append({"flag": "developer_mismatch", "type": "text", "quote": named[1]})

    # цена
    pkind = price_kind(text, listing.get("price_kzt"))
    district = district_of(listing)
    median = prices.median(district, month)
    area = listing.get("area_m2")
    if pkind == "full" and median and area and area > 0 and listing.get("price_kzt"):
        if is_anomaly(listing["price_kzt"], area, median):
            flags.append("price_anomaly")
            evidence.append({"flag": "price_anomaly", "type": "calculation", "price_kzt": listing["price_kzt"],
                             "area_m2": area, "median_kzt_m2": median, "district_id": district, "month": month})

    flags = sorted(dict.fromkeys(flags), key=FLAG_ORDER.index)
    fset = set(flags)
    risk = risk_level(fset, m.status, cstatus, basis)
    missing = list(m.missing)
    advice_ru, advice_kk = build_advice(risk=risk, flags=fset, match_status=m.status, construction_status=cstatus,
                                        basis_status=basis, missing=missing)
    pred = {
        "listing_id": listing["listing_id"],
        "complex_id": cx.complex_id if m.status == "matched" else None,
        "match_status": m.status,
        "match_confidence": m.confidence,
        "construction_scope": construction_scope(m.status, cstatus),
        "price_kind": pkind,
        "flags": flags,
        "risk": risk,
        "evidence": evidence,
        "advice_ru": advice_ru,
        "advice_kk": advice_kk,
    }
    ctx = CheckContext(match=m, complex=cx, record=rec, construction_status=cstatus, basis_status=basis,
                       median=median, district_id=district, month=month, missing=missing,
                       llm_flags=llm_flags, llm_called=llm_called, llm_suggestions=llm_suggestions)
    return pred, ctx


def invalid_quotes(listing: dict, prediction: dict) -> list[str]:
    return [e["quote"] for e in prediction.get("evidence", []) if "quote" in e and e["quote"] not in listing["text"]]
