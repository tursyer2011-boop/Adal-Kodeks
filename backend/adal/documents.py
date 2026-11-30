"""Извлечение текста из TXT, DOCX и текстовых PDF — только в памяти, файл на диск не сохраняется."""

from __future__ import annotations

import io
import re
import zipfile

MAX_BYTES = 5 * 1024 * 1024  # 5 МБ; файл читается из тела запроса в память, на диск не пишется
TOO_BIG = "Файл больше 5 МБ. Загрузите документ до 5 МБ."


class DocumentError(ValueError):
    pass


def _docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            xml = z.read("word/document.xml").decode("utf-8", "ignore")
    except (zipfile.BadZipFile, KeyError) as e:
        raise DocumentError("не удалось прочитать DOCX") from e
    xml = re.sub(r"</w:p>", "\n", xml)
    xml = re.sub(r"<w:tab/>", "\t", xml)
    text = re.sub(r"<[^>]+>", "", xml)
    for a, b in (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'"), ("&amp;", "&")):
        text = text.replace(a, b)
    return text


def _pdf(data: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as e:  # pragma: no cover
        raise DocumentError("для PDF нужен пакет pypdf (requirements.txt)") from e
    try:
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join((p.extract_text() or "") for p in reader.pages[:30])
    except Exception as e:  # noqa: BLE001 — любой битый PDF -> понятная ошибка
        raise DocumentError("не удалось прочитать PDF") from e
    if not text.strip():
        raise DocumentError("в PDF нет текстового слоя (скан); распознавание изображений не выполняется")
    return text


def extract_text(filename: str, data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise DocumentError(TOO_BIG)
    name = filename.lower()
    if name.endswith(".txt"):
        for enc in ("utf-8-sig", "cp1251"):
            try:
                return data.decode(enc)
            except UnicodeDecodeError:
                continue
        raise DocumentError("неизвестная кодировка TXT")
    if name.endswith(".docx"):
        return _docx(data)
    if name.endswith(".pdf"):
        return _pdf(data)
    raise DocumentError("поддерживаются только TXT, DOCX и текстовые PDF")
