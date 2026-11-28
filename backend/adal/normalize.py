"""Нормализация названий, адресов и номеров корпусов (кириллица, казахские буквы, латиница, транслит)."""

from __future__ import annotations

import re
from dataclasses import dataclass

# Всё сводится к латинскому «скелету»: Достық / Достык / Dostyq / Dostyk -> dostyk
_CYR = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z", "и": "i",
    "й": "i", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
    "у": "u", "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "", "ы": "y", "ь": "",
    "э": "e", "ю": "yu", "я": "ya",
    # казахские
    "ә": "a", "ғ": "g", "қ": "k", "ң": "n", "ө": "o", "ұ": "u", "ү": "u", "һ": "h", "і": "i",
}
_LAT = [("kh", "h"), ("q", "k"), ("j", "zh"), ("w", "v"), ("x", "ks"), ("c", "k"), ("ý", "u"), ("á", "a"),
        ("ǵ", "g"), ("ń", "n"), ("ó", "o"), ("ú", "u"), ("ı", "y"), ("ia", "ya"), ("iu", "yu")]

# слова-маркеры комплекса, которые не входят в название
MARKERS = {"zhk", "tk", "kvl", "kvartal", "zhiloi", "kompleks", "turgyn", "ui", "keshen", "keshenі", "rk"}

_QUOTES = re.compile(r"[«»\"“”„'`’]")


def translit(s: str) -> str:
    s = s.lower().replace("ё", "е")
    out = "".join(_CYR.get(ch, ch) for ch in s)
    for a, b in _LAT:
        out = out.replace(a, b)
    return out


def name_key(s: str) -> str:
    """Ключ названия: транслит, без кавычек, маркеров ЖК/ТК и пунктуации."""
    s = _QUOTES.sub(" ", s)
    s = re.sub(r"\bкв-л\b", " ", s, flags=re.I)
    t = translit(s)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    words = [w for w in t.split() if w not in MARKERS]
    return " ".join(words)


def text_key(s: str) -> str:
    """Ключ всего текста (для поиска названий): транслит, только буквы/цифры."""
    t = translit(_QUOTES.sub(" ", s))
    return " " + re.sub(r"[^a-z0-9]+", " ", t).strip() + " "


# ------------------------------------------------------------------ корпус / очередь

@dataclass(frozen=True)
class Building:
    group: str   # "korpus" (корпус/блок/башня) | "ochered"
    value: str   # "1", "a", "b" ...

    def __str__(self) -> str:
        return f"{self.group}:{self.value}"


_LETTER = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "a": "a", "b": "b", "c": "c", "d": "d", "v": "v"}
_ORD_RU = {"перв": "1", "втор": "2", "трет": "3", "четв": "4", "пят": "5"}
_ORD_KK = {"бірінші": "1", "екінші": "2", "үшінші": "3", "төртінші": "4", "бесінші": "5"}

_B_PATTERNS = [
    (r"(?:корпус|корп\.?|korpus)\s*№?\s*(\d+)(?!\d|\s*(?:-?\s*)?(?:мкр|шағын|шагын|микро))", "korpus"),
    (r"\b(\d+)\s*-?\s*(?:корпус|корп)", "korpus"),
    (r"(?:блок|block|blok)\s*№?\s*[«\"]?(\d+|[а-гa-d])\b", "korpus"),
    (r"\b(\d+|[а-гa-d])\s+блог", "korpus"),
    (r"(?:башня|tower)\s*№?\s*(\d+)", "korpus"),
    (r"(?:очередь|очереди|кезек)\s*№?\s*(\d+)", "ochered"),
    (r"\b(\d+)\s*-?\s*(?:я\s+)?(?:очередь|кезек)", "ochered"),
]


def building_of(s: str) -> Building | None:
    low = s.lower()
    for pat, group in _B_PATTERNS:
        m = re.search(pat, low)
        if m:
            v = m.group(1)
            return Building(group, _LETTER.get(v, v))
    m = re.search(r"\b(перв|втор|трет|четв|пят)\w*\s+(башн|корпус|очеред|блок)", low)
    if m:
        return Building("ochered" if m.group(2) == "очеред" else "korpus", _ORD_RU[m.group(1)])
    m = re.search(r"(бірінші|екінші|үшінші|төртінші|бесінші)\s+(мұнара|корпус|кезек|блок)", low)
    if m:
        return Building("ochered" if m.group(2) == "кезек" else "korpus", _ORD_KK[m.group(1)])
    return None


def mentions_building_word(s: str) -> bool:
    return bool(re.search(r"корпус|блок|блог|башн|мұнара|очеред|кезек|tower", s.lower()))


# ------------------------------------------------------------------ адрес

_MKR = re.compile(r"(\d{1,2}\s?[а-гa-dА-ГA-D]?)\s*-?\s*(?:мкр|мкрн|микрорайон|шағын\s*аудан|шагын\s*аудан|ш\.а\.)", re.I)
_MKR2 = re.compile(r"(?:мкр|мкрн|микрорайон)\.?\s*№?\s*(\d{1,2}\s?[а-гa-dА-ГA-D]?)\b", re.I)
_HOUSE = re.compile(r"(?:дом|д\.|здание|зд\.|үй|уч\.|участок)\s*№?\s*(\d+(?:/\d+)?[а-яa-z]?)", re.I)
_HOUSE2 = re.compile(r"\b(\d+(?:/\d+)?)\s*(?:үй|дом)\b", re.I)


def norm_mkr(v: str) -> str:
    v = v.replace(" ", "").upper()
    return v.translate(str.maketrans("АБВГ", "ABVG"))


def mkr_of(s: str | None) -> str | None:
    if not s:
        return None
    m = _MKR.search(s) or _MKR2.search(s)
    return norm_mkr(m.group(1)) if m else None


def house_of(s: str | None) -> str | None:
    if not s:
        return None
    m = _HOUSE.search(s) or _HOUSE2.search(s)
    return m.group(1).lower() if m else None


BIN_RE = re.compile(r"(?<!\d)\d{12}(?!\d)")


def bins_of(s: str) -> list[str]:
    return BIN_RE.findall(s)
