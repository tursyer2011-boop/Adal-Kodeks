"""Извлечение признаков схем оплаты из текста (ТЗ 4.1). Цитата — точная подстрока текста."""

from __future__ import annotations

import re
from dataclasses import dataclass

from rapidfuzz import fuzz

from . import lexicon as L
from .lexicon.schemes import bank_provided
from .normalize import name_key

SCHEME_FLAGS = ("preliminary_contract", "early_booking", "direct_installment", "share_scheme")


@dataclass
class Span:
    start: int
    end: int

    def text(self, s: str) -> str:
        return s[self.start:self.end]


def _split(text: str, start: int, end: int, seps: str) -> list[Span]:
    out, i = [], start
    for m in re.finditer(seps, text[start:end]):
        j = start + m.start()
        out.append(Span(i, j))
        i = start + m.end()
    out.append(Span(i, end))
    return [_trim(text, s) for s in out if text[s.start:s.end].strip()]


def _trim(text: str, s: Span) -> Span:
    a, b = s.start, s.end
    while a < b and text[a] in " \t\n—–-":
        a += 1
    while b > a and text[b - 1] in " \t\n":
        b -= 1
    return Span(a, b)


def sentences(text: str) -> list[Span]:
    # точка внутри «мкр.», «тг.», «ТОО «…».» не мешает: короткие куски склеиваются признаками ниже
    return _split(text, 0, len(text), r"[.!?\n]+(?:\s|$)")


def clauses(text: str, sent: Span) -> list[Span]:
    return _split(text, sent.start, sent.end, r"[,:;](?!\d)\s*|\s[—–]\s")


@dataclass
class TextFlag:
    flag: str
    quote: str


def extract_schemes(text: str) -> list[TextFlag]:
    found: dict[str, TextFlag] = {}
    low = text.lower()
    for sent in sentences(text):
        s_low = low[sent.start:sent.end]
        if L.WARNING.search(s_low) or L.REPORTED.search(s_low):
            continue
        for cl in clauses(text, sent):
            c_low = low[cl.start:cl.end]
            if L.NEGATION.search(c_low):
                continue
            quote = text[cl.start:cl.end]

            if "early_booking" not in found and L.BOOKING_KW.search(c_low):
                if L.PAY_SIGNAL.search(s_low) and not L.BOOKING_FREE.search(s_low):
                    found["early_booking"] = TextFlag("early_booking", quote)
            if "preliminary_contract" not in found and L.PRELIMINARY.search(c_low):
                found["preliminary_contract"] = TextFlag("preliminary_contract", quote)
            if "direct_installment" not in found and L.DIRECT_KW.search(c_low):
                if L.DIRECT_SIGNAL.search(s_low) and not bank_provided(s_low):
                    found["direct_installment"] = TextFlag("direct_installment", quote)
            if "share_scheme" not in found and L.SHARE.search(c_low):
                found["share_scheme"] = TextFlag("share_scheme", quote)
    return [found[f] for f in SCHEME_FLAGS if f in found]


def _dev_key(s: str) -> str:
    s = re.sub(r"\b(тоо|жшс|ип|ао|llp|too)\b", " ", s, flags=re.I)
    s = re.sub(r"\((?:демо|demo|синт\.?)\)", " ", s, flags=re.I)
    return name_key(s)


def developer_in_text(text: str) -> tuple[str, str] | None:
    """(название застройщика, цитата) если застройщик прямо назван."""
    for sent in sentences(text):
        s = text[sent.start:sent.end]
        if L.WARNING.search(s.lower()):
            continue
        m = L.DEVELOPER_NAMED.search(s)
        if m:
            return m.group(1), m.group(0)
    return None


def developer_differs(named: str, registry_dev: str) -> bool:
    if not registry_dev:
        return False
    a, b = _dev_key(named), _dev_key(registry_dev)
    if not a or not b:
        return False
    return fuzz.ratio(a, b) < 85 and fuzz.token_set_ratio(a, b) < 90
