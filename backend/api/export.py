"""Excel-выгрузка таблицы специалиста (openpyxl)."""

from __future__ import annotations

from datetime import date
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RISK_RU = {"red": "Высокий", "yellow": "Средний", "green": "Низкий",
           "insufficient_data": "Недостаточно данных", "not_applicable": "Неприменимо"}
RISK_FILL = {"red": "FDE2E1", "yellow": "FEF3C7", "green": "DCFCE7", "insufficient_data": "E5E7EB",
             "not_applicable": "E0EAF5"}
FLAG_RU = {
    "no_permit": "Нет основания (разрешения/гарантии)",
    "unknown_object": "Объект не найден в реестре",
    "preliminary_contract": "Предварительный договор",
    "early_booking": "Платная бронь",
    "direct_installment": "Рассрочка напрямую застройщику",
    "share_scheme": "Паевая/инвестиционная схема",
    "developer_mismatch": "Другой застройщик",
    "price_anomaly": "Цена ниже 75% медианы",
    "completed": "Дом введён",
}
TYPE_RU = {"text": "Цитата из объявления", "registry": "Запись реестра", "lookup": "Поиск в реестре",
           "calculation": "Расчёт цены"}
MATCH_RU = {"matched": "сопоставлен", "not_found": "не найден в реестре", "insufficient_data": "недостаточно данных"}

HEADER_FILL = PatternFill("solid", fgColor="0F3D3E")
HEADER_FONT = Font(bold=True, color="FFFFFF")
WRAP = Alignment(wrap_text=True, vertical="top")


def _date(s: str | None):
    try:
        return date.fromisoformat(s) if s else None
    except ValueError:
        return s


def _sheet(ws, headers: list[tuple[str, int]], rows: list[list], date_cols: set[int] = frozenset()) -> None:
    ws.append([h for h, _ in headers])
    for i, (_, width) in enumerate(headers, 1):
        ws.column_dimensions[get_column_letter(i)].width = width
        c = ws.cell(row=1, column=i)
        c.fill, c.font, c.alignment = HEADER_FILL, HEADER_FONT, Alignment(wrap_text=True, vertical="center")
    for r in rows:
        ws.append(r)
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = WRAP
            if c.column in date_cols:
                c.number_format = "DD.MM.YYYY"
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def _evidence_text(e: dict) -> str:
    t = e["type"]
    if t == "text":
        return f"«{e['quote']}»"
    if t == "registry":
        return f"{e['field']} = {e['value']} (complex_id {e['complex_id']})"
    if t == "lookup":
        keys = "; ".join(f"{k}: {v}" for k, v in e.get("keys", {}).items())
        return f"Ключи поиска: {keys}. Результат: не найден"
    if t == "calculation":
        per = e["price_kzt"] / e["area_m2"]
        return (f"Цена {e['price_kzt']:,.0f} ₸ / {e['area_m2']} м² = {per:,.0f} ₸/м²; медиана района {e['district_id']} "
                f"за {e['month']}: {e['median_kzt_m2']:,.0f} ₸/м²; порог 75% = {e['median_kzt_m2'] * 0.75:,.0f}").replace(",", " ")
    return ""


def build_workbook(rows: list[dict]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Объявления"
    main_rows = []
    for r in rows:
        p, l = r["prediction"], r["listing"]
        quote = next((e["quote"] for e in p["evidence"] if e["type"] == "text"), "")
        main_rows.append([
            RISK_RU[p["risk"]], r["complex_name"] or "не сопоставлен", r["developer"] or "", ", ".join(FLAG_RU[f] for f in p["flags"]),
            quote, _date(l["date"]), MATCH_RU[p["match_status"]], p["complex_id"] or "", l["listing_id"], l.get("source", ""),
            l["text"],
        ])
    _sheet(ws, [("Приоритет проверки", 18), ("ЖК", 26), ("Застройщик", 26), ("Признаки", 34), ("Цитата", 44),
                ("Дата", 12), ("Сопоставление", 18), ("complex_id", 18), ("ID объявления", 14), ("Источник", 12),
                ("Текст объявления", 70)], main_rows, date_cols={6})
    for i, r in enumerate(rows, 2):
        ws.cell(row=i, column=1).fill = PatternFill("solid", fgColor=RISK_FILL[r["prediction"]["risk"]])

    ev = wb.create_sheet("Доказательства")
    ev_rows = []
    for r in rows:
        p, l = r["prediction"], r["listing"]
        for e in p["evidence"]:
            ev_rows.append([l["listing_id"], RISK_RU[p["risk"]], FLAG_RU.get(e["flag"], e["flag"]), TYPE_RU[e["type"]],
                            _evidence_text(e), e.get("source_ref", ""), _date(l["date"])])
    _sheet(ev, [("ID объявления", 14), ("Приоритет проверки", 18), ("Признак", 30), ("Тип доказательства", 20),
                ("Доказательство", 70), ("Источник (source_ref)", 50), ("Дата объявления", 14)], ev_rows, date_cols={7})

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
