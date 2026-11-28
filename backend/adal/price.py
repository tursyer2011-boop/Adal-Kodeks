"""price_kind по контексту и price_anomaly (ТЗ 4.1, 5.1)."""

from __future__ import annotations

import re

from . import lexicon as L

_AMOUNT = re.compile(
    r"(?<![\d])(\d{1,3}(?:[   ]\d{3})+|\d+(?:[.,]\d+)?)\s*(млн\.?|миллион\w*|тыс\.?|мың)?",
    re.I,
)


def amounts(text: str) -> list[tuple[int, int, int]]:
    """[(сумма в тенге, start, end)]"""
    out = []
    for m in _AMOUNT.finditer(text):
        num = m.group(1).replace(" ", "").replace(" ", "").replace(" ", "").replace(",", ".")
        try:
            v = float(num)
        except ValueError:
            continue
        mult = (m.group(2) or "").lower()
        if mult.startswith(("млн", "миллион")):
            v *= 1_000_000
        elif mult.startswith(("тыс", "мың")):
            v *= 1_000
        out.append((int(round(v)), m.start(), m.end()))
    return out


def _context_kind(text: str, start: int, end: int) -> str | None:
    # контекст в пределах предложения: до 45 символов слева и 25 справа
    left = text[max(0, start - 45):start]
    left = re.split(r"[.!?\n]\s", left)[-1]
    right = re.split(r"[.!?\n]\s", text[end:end + 25])[0]
    ctx = (left + " " + right).lower()
    kinds = []
    if L.DEPOSIT_CTX.search(ctx):
        kinds.append("deposit")
    if L.MONTHLY_CTX.search(ctx):
        kinds.append("monthly")
    if L.BOOKING_CTX.search(ctx):
        kinds.append("booking")
    if not kinds and L.FULL_CTX.search(ctx):
        kinds.append("full")
    if len(set(kinds)) > 1:
        return "conflict"
    return kinds[0] if kinds else None


def price_kind(text: str, price_kzt: float | None) -> str:
    """full / deposit / monthly / unknown. При противоречии — unknown."""
    if not price_kzt or price_kzt <= 0:
        return "unknown"
    kinds = set()
    for v, a, b in amounts(text):
        if abs(v - price_kzt) <= max(1000, 0.01 * price_kzt):
            k = _context_kind(text, a, b)
            if k:
                kinds.add(k)
    if len(kinds) != 1:
        return "unknown"
    k = kinds.pop()
    return k if k in ("full", "deposit", "monthly") else "unknown"


def is_anomaly(price_kzt: float, area_m2: float, median: int) -> bool:
    """Цена за м² строго ниже 75% медианы. Сравнение без округлений: price/area < 0.75*median."""
    return price_kzt * 4 < 3 * median * area_m2
