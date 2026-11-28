"""Уровни риска (приоритет проверки) строго в порядке раздела 4.2 ТЗ."""

from __future__ import annotations

SCHEMES = {"preliminary_contract", "early_booking", "direct_installment", "share_scheme"}
INDEPENDENT = {"developer_mismatch", "price_anomaly"}
COMPLETED_MESSAGE_RU = "Дом введён. Проверка долевого строительства неприменима."
COMPLETED_MESSAGE_KK = "Үй пайдалануға берілген. Үлестік құрылысты тексеру қолданылмайды."


def risk_level(flags: set[str], match_status: str, construction_status: str, basis_status: str) -> str:
    """
    1. Стадия: подтверждённо введённый корпус -> yellow при независимых признаках, иначе not_applicable.
    2. Остальные: red -> yellow -> insufficient_data -> green.
    """
    if match_status == "matched" and construction_status == "completed":
        return "yellow" if flags & INDEPENDENT else "not_applicable"
    schemes = flags & SCHEMES
    if match_status == "matched" and construction_status == "building" and "no_permit" in flags and schemes:
        return "red"
    if (flags & INDEPENDENT or "no_permit" in flags
            or (match_status == "matched" and construction_status == "problem")
            or (match_status == "matched" and construction_status == "building" and schemes)):
        return "yellow"
    if match_status != "matched" or construction_status not in ("building", "problem") \
            or basis_status not in ("permit", "guarantee"):
        return "insufficient_data"
    return "green"


def construction_scope(match_status: str, construction_status: str) -> str:
    if match_status != "matched":
        return "unknown"
    return {"completed": "completed", "building": "pre_completion", "problem": "pre_completion"}.get(
        construction_status, "unknown")
