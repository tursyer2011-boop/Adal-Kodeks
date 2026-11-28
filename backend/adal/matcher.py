"""Сопоставление объявления с корпусом реестра (ТЗ 4, 5.3)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from rapidfuzz import fuzz

from .normalize import Building, bins_of, building_of, house_of, mkr_of, name_key, text_key
from .registry import Complex, Registry

NAME_THRESHOLD = 92

_W = r"[^\s,.:;!?()«»\"“”]+"
_AFTER = re.compile(rf"(?:\bжк\b|\bzhk\b|жилой\s+комплекс|жилом\s+комплексе)\s*[«\"“]?\s*({_W}(?:\s+{_W}){{0,3}})", re.I)
_BEFORE = re.compile(rf"((?:{_W}\s+){{0,2}}{_W})\s+(?:тк|жк|zhk)\b", re.I)
_QUOTED = re.compile(r"[«\"“]([^»\"”]{2,40})[»\"”]")

# слова, на которых обрывается название (после транслита)
_STOP = {"korpus", "korp", "blok", "blogy", "ochered", "ocheredi", "kezek", "mkr", "mkrn", "dom", "ui", "zdanie",
         "uch", "uchastok", "kv", "kvartira", "kvartiry", "kvartiru", "shagyn", "audan", "bashnya", "tower",
         "prodaetsya", "prodaem", "prodam", "prodayutsya", "satylady", "v", "na", "i", "s", "ot", "u", "po",
         "novyi", "novom", "novostroika", "sdannyi", "sdannom", "pater", "paterler", "zhana", "zhaңa",
         "kompleks", "zhilom", "zhiloi"}


@dataclass
class MatchResult:
    status: str                      # matched | not_found | insufficient_data
    complex: Complex | None
    confidence: float
    lookup_keys: dict[str, str] = field(default_factory=dict)
    missing: list[str] = field(default_factory=list)   # complex_name | address | building
    candidates: list[str] = field(default_factory=list)
    name_phrase: str | None = None
    building: Building | None = None


def _clean_words(words: list[str]) -> list[str]:
    out = []
    for w in words:
        if w in _STOP or w.isdigit():
            break
        out.append(w)
    return out


def name_phrases(text: str) -> list[tuple[str, str]]:
    """Возможные названия ЖК в тексте: (ключ, исходный фрагмент)."""
    found: list[tuple[str, str]] = []
    for m in _AFTER.finditer(text):
        raw = m.group(1)
        words = _clean_words(name_key(raw).split())
        if words:
            found.append((" ".join(words), raw))
    for m in _BEFORE.finditer(text):
        raw = m.group(1)
        words = [w for w in name_key(raw).split()]
        # берём хвосты длиной 1..3 слова: «Квартира в Demo Tan ЖК» -> tan, demo tan
        for k in range(1, min(3, len(words)) + 1):
            tail = words[-k:]
            if any(w in _STOP or w.isdigit() for w in tail):
                break
            found.append((" ".join(tail), raw))
    for m in _QUOTED.finditer(text):
        k = name_key(m.group(1))
        if k and not re.search(r"тоо|жшс|ип\b", m.group(0), re.I):
            found.append((k, m.group(1)))
    return found


def _score(c: Complex, phrases: list[tuple[str, str]], tkey: str) -> float:
    best = 0.0
    for key in c.name_keys:
        if phrases:
            for p, _ in phrases:
                best = max(best, fuzz.ratio(key, p))
        elif len(key) >= 8 or " " in key:
            # без маркера ЖК/ТК короткие однословные названия не ищем: «мұнара» — это и «башня»
            if f" {key} " in tkey:
                best = 100.0
            elif len(key) >= 10:
                best = max(best, fuzz.partial_ratio(key, tkey))
    return best


def _same_building(a: Building, b: Building) -> bool:
    return a.value == b.value and (a.group == b.group or "korpus" in (a.group, b.group) and a.group == b.group)


def match(text: str, address_raw: str | None, registry: Registry) -> MatchResult:
    full = text + (" " + address_raw if address_raw else "")
    phrases = name_phrases(full)
    tkey = text_key(full)
    tb = building_of(full)
    t_mkr = mkr_of(full)
    t_house = house_of(full)
    bins = set(bins_of(full))

    scored: list[tuple[float, Complex]] = []
    for c in registry:
        s = _score(c, phrases, tkey)
        if c.developer_bin and c.developer_bin in bins:
            s = max(s, 95.0)
        if s >= NAME_THRESHOLD:
            scored.append((s, c))

    via_address = False
    if not scored and t_mkr and t_house:
        for c in registry:
            if c.mkr == t_mkr and c.house and c.house == t_house:
                scored.append((90.0, c))
                via_address = True

    phrase_raw = phrases[0][1].strip() if phrases else None

    if not scored:
        if phrase_raw and t_mkr and t_house:
            return MatchResult("not_found", None, 0.0,
                               lookup_keys={"name": phrase_raw, "address": f"{t_mkr} мкр, дом {t_house}"},
                               name_phrase=phrase_raw, building=tb)
        missing = ["complex_name"]
        if not (t_mkr and t_house):
            missing.append("address")
        if not tb:
            missing.append("building")
        return MatchResult("insufficient_data", None, 0.1 if (t_mkr or tb) else 0.0, missing=missing,
                           name_phrase=phrase_raw, building=tb)

    top = max(s for s, _ in scored)
    cands = [(s, c) for s, c in scored if s >= top - 3]

    if tb:
        exact = [(s, c) for s, c in cands if c.building and c.building.value == tb.value
                 and (c.building.group == tb.group)]
        if exact:
            cands = exact
        else:
            level = [(s, c) for s, c in cands if c.building is None]
            if level:
                cands = level
            else:  # корпус указан, но в реестре такого нет
                name = cands[0][1].display_name
                return MatchResult("not_found", None, 0.0,
                                   lookup_keys={"name": name, "building": str(tb),
                                                "address": f"{t_mkr} мкр" if t_mkr else ""},
                                   candidates=[c.complex_id for _, c in cands], name_phrase=phrase_raw, building=tb)

    if len(cands) > 1:
        return MatchResult("insufficient_data", None, round(top / 100 * 0.4, 2),
                           missing=["building"], candidates=[c.complex_id for _, c in cands],
                           name_phrase=phrase_raw, building=tb)

    s, c = cands[0]
    conf = s / 100
    if c.building is None:
        conf *= 0.7          # запись без привязки к корпусу
    elif tb is None:
        conf *= 0.8          # единственный кандидат, корпус в тексте не назван
    if t_mkr and c.mkr and t_mkr != c.mkr:
        conf *= 0.7
    if via_address:
        conf *= 0.9
    return MatchResult("matched", c, round(min(conf, 1.0), 2), candidates=[c.complex_id],
                       name_phrase=phrase_raw, building=tb)
