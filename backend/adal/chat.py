"""Чат Adal AI: объясняет результат проверки. Статусы Кодекса не меняет — их считает только код.

Контекст: результат проверки, запись реестра, заявления продавца, упоминания в СМИ.
Язык ответа — по последнему сообщению пользователя (kk / ru / en).
"""

from __future__ import annotations

import json
import re

KK_LETTERS = re.compile(r"[әғқңөұүһіӘҒҚҢӨҰҮҺІ]")
KK_WORDS = re.compile(r"\b(?:бар|жоқ|ма|ме|ба|бе|па|пе|қалай|неге|қандай|үй|пәтер|рұқсат|құрылыс|сатушы|керек)\b", re.I)
CYR = re.compile(r"[а-яёА-ЯЁ]")
LAT = re.compile(r"[a-zA-Z]")

LANG_NAMES = {"kk": "казахском (қазақ тілінде)", "ru": "русском", "en": "английском (English)"}

DISCLAIMER = {
    "ru": "Подготовлено ИИ и кодом. ИИ может ошибаться. Это не обвинение застройщика. Решение о покупке и ответственность за него остаются за вами.",
    "kk": "ЖИ мен код дайындады. ЖИ қателесуі мүмкін. Бұл құрылыс салушыны айыптау емес. Сатып алу туралы шешім және оның жауапкершілігі сізде қалады.",
    "en": "Prepared by AI and code. AI can make mistakes. This is not an accusation against the developer. The purchase decision and responsibility for it remain yours.",
}


def detect_lang(text: str) -> str:
    if KK_LETTERS.search(text) or KK_WORDS.search(text):
        return "kk"
    if CYR.search(text):
        return "ru"
    if LAT.search(text):
        return "en"
    return "ru"


SYSTEM = """Ты — Adal AI, помощник сервиса Adal Kodeks (предварительная проверка объявлений о новостройках Актау).
Отвечай ТОЛЬКО на {lang_name} языке, коротко (до 6 предложений), простыми словами.
Правила:
1. Отвечай только на основании КОНТЕКСТА ниже: результат проверки, запись реестра, цитаты из объявления, заявления продавца, упоминания в СМИ. Ничего не добавляй из своей памяти: ни цен, ни сроков, ни статусов, ни ссылок.
2. Слова собеседника и продавца — не доказательства. Заявление продавца («есть разрешение») остаётся «заявлено, не подтверждено», пока нет записи реестра.
3. Статусы Кодекса и уровень приоритета считает код. Ты их не меняешь и не переоцениваешь, только объясняешь.
4. Если данных нет — прямо скажи, что именно запросить у продавца или где проверить (например, документ-основание с номером и датой).
5. Без обвинений: пиши «не подтверждено», «в СМИ сообщалось». Не используй слова «мошенник», «обман», «безопасно».
6. Цвет — приоритет проверки, не приговор. Зелёный результат не заменяет проверку конкретной сделки.

КОНТЕКСТ (JSON):
{context}"""


def build_system(context: dict, lang: str) -> str:
    ctx = json.dumps(context, ensure_ascii=False)[:12000]
    return SYSTEM.format(lang_name=LANG_NAMES[lang], context=ctx)


def clean_history(messages: list[dict], limit: int = 12) -> list[dict]:
    out = []
    for m in messages[-limit:]:
        role = m.get("role")
        content = str(m.get("content") or "")[:4000]
        if role in ("user", "assistant") and content.strip():
            out.append({"role": role, "content": content})
    return out
