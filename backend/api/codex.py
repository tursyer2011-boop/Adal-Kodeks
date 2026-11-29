"""9 пунктов «Кодекса» для покупателя. Только представление результата проверки.

Статусы: ok — подтверждено; violated — нарушение подтверждено источником (только no_permit = confirmed_absent);
found_in_text — продавец сам предлагает схему (цитата) или расчёт/запись показывают расхождение;
not_found_in_text — схема в тексте не найдена (отсутствие фразы не доказывает отсутствие схемы);
unconfirmed — не удалось подтвердить; not_applicable — дом введён.
"""

from __future__ import annotations

from adal.pipeline import CheckContext

TITLES = {
    "identified": ("Объект опознан", "Нысан анықталды"),
    "not_completed": ("Дом ещё не введён", "Үй әлі пайдалануға берілмеген"),
    "basis": ("Есть основание привлечения денег (разрешение или гарантия)", "Ақша тартуға негіз бар (рұқсат немесе кепілдік)"),
    "no_preliminary": ("Нет предварительного договора", "Алдын ала шарт жоқ"),
    "no_booking": ("Нет платной брони", "Ақылы бронь жоқ"),
    "no_direct": ("Нет оплаты напрямую застройщику", "Құрылыс салушыға тікелей төлем жоқ"),
    "no_share": ("Нет паевых схем", "Пайлық схемалар жоқ"),
    "developer_match": ("Застройщик совпадает", "Құрылыс салушы сәйкес келеді"),
    "price_ok": ("Цена не ниже 75% медианы", "Баға медиананың 75%-ынан төмен емес"),
}


def _item(key: str, status: str, evidence: list[dict], note: str | None = None) -> dict:
    return {"key": key, "title_ru": TITLES[key][0], "title_kk": TITLES[key][1], "status": status,
            "evidence": evidence, "note": note}


def _reg(ctx: CheckContext, field: str, value: str) -> list[dict]:
    if not ctx.complex or not ctx.record:
        return []
    return [{"type": "registry", "complex_id": ctx.complex.complex_id, "source_ref": ctx.record.source_ref,
             "field": field, "value": value, "valid_from": ctx.record.valid_from, "valid_to": ctx.record.valid_to}]


def build_codex(pred: dict, ctx: CheckContext, listing: dict) -> list[dict]:
    flags = set(pred["flags"])
    ev = pred["evidence"]
    by = lambda *fs: [e for e in ev if e["flag"] in fs]  # noqa: E731
    matched = pred["match_status"] == "matched"
    completed = pred["construction_scope"] == "completed"
    na_note = "Дом введён. Проверка долевого строительства неприменима."

    items = []
    if matched:
        items.append(_item("identified", "ok", _reg(ctx, "complex_id", ctx.complex.display_name)))
    else:
        note = "Объект не найден в реестре." if pred["match_status"] == "not_found" else \
            "Не хватает сведений: " + ", ".join(ctx.missing or ["реквизиты объекта"]) + "."
        items.append(_item("identified", "unconfirmed", by("unknown_object"), note))

    if completed:
        items.append(_item("not_completed", "not_applicable", by("completed"), na_note))
    elif pred["construction_scope"] == "pre_completion":
        items.append(_item("not_completed", "ok", _reg(ctx, "construction_status", ctx.construction_status)))
    else:
        items.append(_item("not_completed", "unconfirmed", [], "Стадия строительства по реестру не подтверждена."))

    if completed:
        items.append(_item("basis", "not_applicable", [], na_note))
    elif "no_permit" in flags:
        items.append(_item("basis", "violated", by("no_permit")))
    elif matched and ctx.basis_status in ("permit", "guarantee"):
        items.append(_item("basis", "ok", _reg(ctx, "basis_status", ctx.basis_status)))
    else:
        items.append(_item("basis", "unconfirmed", _reg(ctx, "basis_status", ctx.basis_status),
                           "Основание в реестре на дату объявления не подтверждено (unknown)."))

    for key, flag in (("no_preliminary", "preliminary_contract"), ("no_booking", "early_booking"),
                      ("no_direct", "direct_installment"), ("no_share", "share_scheme")):
        if flag in flags:
            items.append(_item(key, "found_in_text", by(flag)))
        elif completed:
            items.append(_item(key, "not_applicable", [], na_note))
        else:
            items.append(_item(key, "not_found_in_text", [], "Не обнаружено в тексте. Отсутствие фразы не доказывает отсутствие схемы."))

    if "developer_mismatch" in flags:
        items.append(_item("developer_match", "found_in_text", by("developer_mismatch")))
    elif matched:
        items.append(_item("developer_match", "ok", [], "Другой застройщик в тексте не назван."))
    else:
        items.append(_item("developer_match", "unconfirmed", [], "Объект не сопоставлен с реестром."))

    if "price_anomaly" in flags:
        items.append(_item("price_ok", "found_in_text", by("price_anomaly")))
    elif pred["price_kind"] == "full" and ctx.median and listing.get("area_m2"):
        calc = {"type": "calculation", "price_kzt": listing["price_kzt"], "area_m2": listing["area_m2"],
                "median_kzt_m2": ctx.median, "district_id": ctx.district_id, "month": ctx.month}
        items.append(_item("price_ok", "ok", [calc]))
    else:
        reason = "Сумма в объявлении — не полная цена." if pred["price_kind"] in ("deposit", "monthly") else \
            "Нет полной цены, площади или медианы района — расчёт пропущен."
        items.append(_item("price_ok", "unconfirmed", [], reason))
    return items
