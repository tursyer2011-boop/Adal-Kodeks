"""Заявления продавца и сведения из документов (правила, без LLM).

Заявление — это то, что продавец сам утверждает: «есть разрешение № …», «оплата только по ДДУ».
Каждое заявление несёт ТОЧНУЮ цитату (подстроку текста). Заявления никогда не меняют basis_status,
флаги и уровень риска: это только «заявлено продавцом, не подтверждено» и вопрос «Чем подтверждено?».
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from . import lexicon as L
from .extract import extract_schemes, sentences

_NUM = r"(?:№|N|No\.?|нөмір\w*)\s*([A-ZА-ЯЁӘҒҚҢӨҰҮҺІ0-9][\w/\-.]{1,30}\w)"
_DATE = r"(\d{1,2}[./]\d{1,2}[./]\d{2,4}|\d{4}-\d{2}-\d{2})"

KINDS: list[tuple[str, re.Pattern]] = [
    ("permit", re.compile(r"разрешени\w*|рұқсат\w*", re.I)),
    ("guarantee", re.compile(r"(?:гаранти\w*|кепілдік\w*).*(?:един\w+\s+оператор\w*|бірыңғай\s+оператор\w*|байтерек|бәйтерек|кжк|қтқ)"
                             r"|(?:един\w+\s+оператор\w*|бірыңғай\s+оператор\w*|байтерек|бәйтерек).*(?:гаранти\w*|кепілдік\w*)", re.I)),
    ("ddu_only", re.compile(r"(?:только|тек|исключительно).*(?:дду|долев\w+\s+участи\w*|үлестік\s+қатысу\w*|үқш)", re.I)),
    ("escrow", re.compile(r"эскроу|escrow", re.I)),
]
NEG = re.compile(r"\bнет\b|\bне\s+(?:име|выда|получ|оформ|предостав)|жоқ|отсутств|пока\s+не\b|без\s+разрешени", re.I)

DEVELOPER = re.compile(
    r"(?:застройщик|құрылыс\s+салушы|девелопер)\w*\s*[:\-—]?\s+("
    r"(?:ТОО|АО|LLP|ЖШС)\s*[«\"“][^»\"”]{2,40}[»\"”]|[«\"“][^»\"”]{2,40}[»\"”]|(?:ТОО|АО|LLP|ЖШС)\s+[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ][\w\-]+)", re.I)


@dataclass
class Claim:
    kind: str           # permit | guarantee | ddu_only | escrow | developer
    quote: str          # точная подстрока текста
    number: str | None = None
    date: str | None = None
    value: str | None = None
    status: str = "claimed"  # всегда «заявлено, не подтверждено»

    def as_dict(self) -> dict:
        return asdict(self)


def _negated(s: str) -> bool:
    return bool(NEG.search(s) or L.NEGATION.search(s.lower()))


def extract_claims(text: str) -> list[Claim]:
    out: list[Claim] = []
    for sp in sentences(text):
        sent = text[sp.start:sp.end].strip(" 	,;—–-")
        if len(sent) < 6 or sent not in text or _negated(sent):
            continue
        for kind, rx in KINDS:
            if rx.search(sent):
                num = re.search(_NUM, sent, re.I)
                dt = re.search(_DATE, sent)
                out.append(Claim(kind, sent, number=num.group(1) if num else None, date=dt.group(1) if dt else None))
    for m in DEVELOPER.finditer(text):
        quote = m.group(0).strip()
        if quote in text and not _negated(quote):
            out.append(Claim("developer", quote, value=m.group(1).strip()))
    return out


def read_document(text: str) -> dict:
    """Демо-проверка документа: схемы оплаты (правила), номер и дата разрешения, застройщик.
    Подлинность документа не проверяется: только чтение текста."""
    schemes = [{"flag": f.flag, "quote": f.quote} for f in extract_schemes(text)]
    claims = [c.as_dict() for c in extract_claims(text)]
    return {"schemes": schemes, "claims": claims}
