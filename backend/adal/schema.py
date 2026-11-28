"""Проверка формата предсказания по ТЗ 5.2–5.3 (pydantic)."""

from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, ValidationError

Flag = Literal["no_permit", "unknown_object", "preliminary_contract", "early_booking", "direct_installment",
               "share_scheme", "developer_mismatch", "price_anomaly", "completed"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TextEv(_Strict):
    flag: Flag
    type: Literal["text"]
    quote: str = Field(min_length=1)


class RegistryEv(_Strict):
    flag: Flag
    type: Literal["registry"]
    complex_id: str
    source_ref: str = Field(min_length=1)
    field: str
    value: str


class LookupEv(_Strict):
    flag: Flag
    type: Literal["lookup"]
    keys: dict[str, str]
    match_status: Literal["not_found"]
    registry_date: str | None = None


class CalcEv(_Strict):
    flag: Flag
    type: Literal["calculation"]
    price_kzt: float = Field(gt=0)
    area_m2: float = Field(gt=0)
    median_kzt_m2: float = Field(gt=0)
    district_id: str
    month: str


Evidence = Annotated[Union[TextEv, RegistryEv, LookupEv, CalcEv], Field(discriminator="type")]


class Prediction(_Strict):
    listing_id: str
    complex_id: str | None
    match_status: Literal["matched", "not_found", "insufficient_data"]
    match_confidence: float = Field(ge=0, le=1)
    construction_scope: Literal["pre_completion", "completed", "unknown"]
    price_kind: Literal["full", "deposit", "monthly", "unknown"]
    flags: list[Flag]
    risk: Literal["red", "yellow", "green", "insufficient_data", "not_applicable"]
    evidence: list[Evidence]
    advice_ru: str = Field(min_length=1)
    advice_kk: str = Field(min_length=1)


def prediction_errors(p: dict) -> list[str]:
    try:
        obj = Prediction.model_validate(p)
    except ValidationError as e:
        return [f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors()]
    errs = []
    if obj.match_status != "matched" and obj.complex_id is not None:
        errs.append("complex_id должен быть null при match_status != matched")
    if len(set(obj.flags)) != len(obj.flags):
        errs.append("повторяющиеся flags")
    for f in obj.flags:
        if not any(e.flag == f for e in obj.evidence):
            errs.append(f"нет доказательства для флага {f}")
    return errs
