"""Белый список ссылок: только source_ref из data/registry*.csv и url из data/media_mentions.csv.

ИИ-слой может выбрать подходящую запись из этих файлов и объяснить связь с ЖК, но не создаёт новые URL:
любая ссылка в ответе, которой нет в файлах, вырезается кодом.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

URL = re.compile(r"https?://[^\s<>\"'«»()\[\]]+")
REMOVED = "[ссылка удалена: её нет в проверенных файлах]"


def _norm(u: str) -> str:
    return u.rstrip(".,;:!?)»").rstrip("/")


def allowed_urls(source_refs: Iterable[str], media_urls: Iterable[str]) -> set[str]:
    out: set[str] = set()
    for s in list(source_refs) + list(media_urls):
        for m in URL.finditer(s or ""):
            out.add(_norm(m.group(0)))
    return out


def filter_links(text: str, allowed: set[str]) -> tuple[str, list[str]]:
    """Вырезает ссылки, которых нет в allowed. Возвращает (текст, вырезанные ссылки)."""
    removed: list[str] = []

    def repl(m: re.Match) -> str:
        url = m.group(0)
        core = _norm(url)
        if core in allowed:
            return url
        removed.append(core)
        return REMOVED + url[len(core):] if url.startswith(core) else REMOVED

    return URL.sub(repl, text or ""), removed
