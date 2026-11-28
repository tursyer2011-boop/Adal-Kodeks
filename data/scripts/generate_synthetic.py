"""Генератор синтетических объявлений и их разметки (ТЗ, раздел 6.2, Приложение А).

Создаёт (детерминированно, фиксированный seed):
    data/registry_synthetic.csv        учебные записи реестра (вымышленные ЖК «Демо …»)
    data/market_prices_synthetic.csv   учебные медианы цены за м²
    data/listings_train.jsonl, data/listings_val.jsonl   объявления (source="synthetic")
    data/labels_train.jsonl,   data/labels_val.jsonl     ожидаемая разметка

Все ЖК, застройщики и записи реестра здесь ВЫМЫШЛЕНЫ (префикс «Демо», complex_id DEMO-/SYN-).
Исключение: несколько объявлений упоминают реальные ЖК из data/registry.csv — их разметка
выводится только из этих записей реестра (см. docs/annotation.md).

Разметка ставится по сценарию, из которого собран текст, и по правилам раздела 4 ТЗ
(функция gold()), а не по ключевым словам текста. Валидация собирается из ОТЛОЖЕННЫХ
формулировок (каждый третий вариант фразы), которые не встречаются в train.

Запуск:  py -3.12 data/scripts/generate_synthetic.py
"""

from __future__ import annotations

import csv
import json
import random
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parents[1]
REAL_REGISTRY = DATA / "registry.csv"
LOOKUP_DATE = "2026-11-28"

# ---------------------------------------------------------------- реестр (синтетика)

REG_FIELDS = ["complex_id", "name_variants", "address", "land_plot", "building", "developer", "developer_bin",
              "construction_status", "basis_status", "valid_from", "valid_to", "source_ref", "document_ref", "notes"]

SYN_NOTE = "СИНТЕТИКА: учебная запись для разметки (ТЗ 6.2), не реальный объект"


@dataclass
class Complex:
    key: str
    complex_id: str
    ru: list[str]                 # варианты названия на русском
    kk: list[str]                 # на казахском
    lat: list[str]                # латиница / транслит
    bld_ru: str | None            # «корпус 1», None = корпус не указан
    bld_kk: str | None
    mkr: str | None               # «17»
    district: str | None
    developer: str
    status: str
    basis: str
    valid_from: str
    valid_to: str = ""
    source_ref: str = ""
    extra_periods: list[tuple[str, str, str, str]] = field(default_factory=list)  # (basis, from, to, source_ref)
    real: bool = False


SYN = [
    Complex("demo", "DEMO-C1", ["ЖК Демо"], ["Демо ТК"], ["Demo ZhK"], "корпус 1", "1-корпус", "17", "aktau-17",
            "ТОО «Демо Құрылыс»", "building", "confirmed_absent", "2026-11-01", source_ref="DEMO-R1"),
    Complex("shuaq1", "SYN-SHUAQ-1", ["ЖК Демо Шуақ", "ЖК Демо Шуак"], ["Демо Шуақ ТК"], ["Demo Shuaq", "Demo Shuak"],
            "корпус 1", "1-корпус", "17", "aktau-17", "ТОО «Шуақ Демо Құрылыс»", "building", "confirmed_absent",
            "2026-01-15", source_ref="SYN-R02"),
    Complex("shuaq2", "SYN-SHUAQ-2", ["ЖК Демо Шуақ", "ЖК Демо Шуак"], ["Демо Шуақ ТК"], ["Demo Shuaq", "Demo Shuak"],
            "корпус 2", "2-корпус", "17", "aktau-17", "ТОО «Шуақ Демо Құрылыс»", "building", "permit",
            "2026-03-01", source_ref="SYN-R03"),
    Complex("zhag_a", "SYN-ZHAGALAU-A", ["ЖК Демо Жағалау", "ЖК Демо Жагалау"], ["Демо Жағалау ТК"],
            ["Demo Zhagalau", "Demo Jagalau"], "блок А", "А блогы", "11", "aktau-11",
            "ТОО «Жағалау Демо Девелопмент»", "building", "guarantee", "2026-02-10", source_ref="SYN-R04"),
    Complex("zhag_b", "SYN-ZHAGALAU-B", ["ЖК Демо Жағалау", "ЖК Демо Жагалау"], ["Демо Жағалау ТК"],
            ["Demo Zhagalau", "Demo Jagalau"], "блок Б", "Б блогы", "11", "aktau-11",
            "ТОО «Жағалау Демо Девелопмент»", "building", "permit", "2026-04-01", source_ref="SYN-R05"),
    Complex("sapar1", "SYN-SAPAR-1", ["ЖК Демо Сапар"], ["Демо Сапар ТК"], ["Demo Sapar"], "корпус 1", "1-корпус",
            "32А", "aktau-32A", "ТОО «Сапар Демо Строй»", "completed", "permit", "2026-05-20", source_ref="SYN-R06"),
    Complex("sapar2", "SYN-SAPAR-2", ["ЖК Демо Сапар"], ["Демо Сапар ТК"], ["Demo Sapar"], "корпус 2", "2-корпус",
            "32А", "aktau-32A", "ТОО «Сапар Демо Строй»", "completed", "permit", "2026-07-01", source_ref="SYN-R07"),
    Complex("orman", "SYN-ORMAN-1", ["ЖК Демо Орман"], ["Демо Орман ТК"], ["Demo Orman"], "корпус 1", "1-корпус",
            "14", "aktau-14", "ТОО «Орман Демо Групп»", "building", "unknown", "2026-01-10", source_ref="SYN-R08"),
    Complex("qainar", "SYN-QAINAR-Q1", ["ЖК Демо Қайнар", "ЖК Демо Кайнар"], ["Демо Қайнар ТК"],
            ["Demo Qainar", "Demo Kainar"], "очередь 1", "1-кезек", "29А", "aktau-29A", "ТОО «Қайнар Демо Инвест»",
            "problem", "unknown", "2025-12-01", source_ref="SYN-R09"),
    Complex("zhuldyz1", "SYN-ZHULDYZ-1", ["ЖК Демо Жұлдыз", "ЖК Демо Жулдыз"], ["Демо Жұлдыз ТК"],
            ["Demo Zhuldyz", "Demo Juldyz"], "корпус 1", "1-корпус", "19", "aktau-19", "ТОО «Жұлдыз Демо»",
            "building", "confirmed_absent", "2026-02-01", source_ref="SYN-R10"),
    Complex("zhuldyz2", "SYN-ZHULDYZ-2", ["ЖК Демо Жұлдыз", "ЖК Демо Жулдыз"], ["Демо Жұлдыз ТК"],
            ["Demo Zhuldyz", "Demo Juldyz"], "корпус 2", "2-корпус", "19", "aktau-19", "ТОО «Жұлдыз Демо»",
            "building", "confirmed_absent", "2026-02-01", source_ref="SYN-R11"),
    # смена основания во времени: confirmed_absent до 01.10.2026, затем permit
    Complex("tan", "SYN-TAN-1", ["ЖК Демо Таң", "ЖК Демо Тан"], ["Демо Таң ТК"], ["Demo Tan"], "корпус 1", "1-корпус",
            "41", "aktau-41", "ТОО «Таң Демо Құрылыс»", "building", "confirmed_absent", "2026-03-01", "2026-10-01",
            source_ref="SYN-R12", extra_periods=[("permit", "2026-10-01", "", "SYN-R13")]),
]

# реальные записи (статусы берутся из data/registry.csv, тексты — синтетические)
REAL = [
    Complex("premier", "AKT-PREMIER", ["ЖК Премьер"], ["Премьер ТК"], ["Premier"], None, None, "14", "aktau-14",
            "", "building", "permit", "2024-11-04", real=True),
    Complex("dostyq", "AKT-DOSTYQ", ["ЖК Достык", "ЖК Достық"], ["Достық ТК"], ["Dostyq"], None, None, "20", "aktau-20",
            "", "building", "permit", "2024-11-04", real=True),
    Complex("terranova", "AKT-TERRANOVA", ["ЖК Terra Nova", "ЖК Терра Нова"], ["Terra Nova ТК"], ["Terra Nova"],
            None, None, None, None, "", "unknown", "unknown", "", real=True),
    Complex("batys", "AKT-BATYSPARK", ["ЖК Батыс Парк", "ЖК Batys Park"], ["Батыс Парк ТК"], ["Batys Park"],
            None, None, None, None, "", "unknown", "unknown", "", real=True),
    Complex("aqtas", "AKT-AQTASHILLS", ["ЖК Актас Хиллс", "ЖК Aqtas Hills"], ["Ақтас Хиллс ТК"], ["Aqtas Hills"],
            None, None, None, None, "", "unknown", "unknown", "", real=True),
    Complex("yrys", "AKT-YRYS", ["ЖК Ырыс"], ["Ырыс ТК"], ["Yrys"], None, None, None, None, "", "unknown", "unknown",
            "", real=True),
]

CX = {c.key: c for c in SYN + REAL}

MEDIANS = {"aktau-11": 400000, "aktau-17": 420000, "aktau-14": 380000, "aktau-32A": 450000,
           "aktau-29A": 360000, "aktau-19": 410000, "aktau-41": 430000, "aktau-30": 390000}
MEDIAN_MONTHS = ["2026-08", "2026-09", "2026-10", "2026-11", "2026-12"]

FOREIGN_DEV = {"ru": ["ТОО «Иной Девелопмент (демо)»", "ТОО «Чужой Строй (демо)»", "ТОО «Басқа Құрылыс (демо)»"],
               "kk": ["«Басқа Құрылыс (демо)» ЖШС", "«Өзге Девелопмент (демо)» ЖШС", "«Чужой Строй (демо)» ЖШС"]}


def real_registry() -> dict[str, dict]:
    with REAL_REGISTRY.open(encoding="utf-8") as f:
        return {r["complex_id"]: r for r in csv.DictReader(f)}


def registry_rows() -> list[dict]:
    rows = []
    for c in SYN:
        periods = [(c.basis, c.valid_from, c.valid_to, c.source_ref)] + c.extra_periods
        for basis, vf, vt, ref in periods:
            rows.append({
                "complex_id": c.complex_id,
                "name_variants": "|".join(dict.fromkeys(c.ru + c.kk + c.lat)),
                "address": f"г. Актау, {c.mkr} мкр. (вымышленный)",
                "land_plot": "уч. 1 (вымышленный)",
                "building": c.bld_ru or "",
                "developer": c.developer,
                "developer_bin": "",
                "construction_status": c.status,
                "basis_status": basis,
                "valid_from": vf,
                "valid_to": vt,
                "source_ref": f"{ref} (synthetic, {LOOKUP_DATE})" if not ref.startswith("DEMO") else ref,
                "document_ref": "synthetic",
                "notes": SYN_NOTE + (" — пример DEMO-01 из ТЗ 5.2" if c.key == "demo" else ""),
            })
    return rows


def basis_at(c: Complex, d: str) -> tuple[str, str] | None:
    """Основание и source_ref записи, действующей на дату d (valid_from <= d < valid_to)."""
    periods = [(c.basis, c.valid_from, c.valid_to, c.source_ref)] + c.extra_periods
    for basis, vf, vt, ref in periods:
        if (not vf or vf <= d) and (not vt or d < vt):
            return basis, ref
    return None


# ---------------------------------------------------------------- фразы

P = {
    ("early_booking", "ru"): ["бронь за {amt} тенге", "внесите задаток {amt} тг, чтобы закрепить квартиру",
                              "закрепим квартиру за вами после оплаты {amt} ₸", "платное бронирование — {amt} тенге",
                              "для брони достаточно перевести {amt} тенге", "квартира бронируется после взноса {amt} тг"],
    ("early_booking", "kk"): ["пәтерді брондау үшін {amt} теңге енгізіңіз", "бронь жасау — {amt} теңге",
                              "пәтерді сізге бекітіп қоямыз, кепілпұл {amt} теңге",
                              "{amt} теңге төлеп, пәтерді брондап қойыңыз", "брондау ақысы {amt} теңге",
                              "пәтерді бекіту үшін {amt} теңге алдын ала төлейсіз"],
    ("early_booking", "mixed"): ["бронь жасау {amt} тг", "бронь {amt} теңге, қалғаны кейін",
                                 "кепілпұл {amt} тг, квартира закрепляется за вами", "предоплата {amt} теңге для брони",
                                 "брондау {amt} тенге", "квартираны бронь етеміз {amt} тг"],
    ("preliminary_contract", "ru"): ["оформление по предварительному договору купли-продажи",
                                     "заключаем предварительный ДКП", "продажа через предварительный договор",
                                     "сначала подписываем предварительный договор, основной после сдачи",
                                     "договор предварительный, у нотариуса",
                                     "оформляем предварительный договор купли-продажи квартиры"],
    ("preliminary_contract", "kk"): ["алдын ала сатып алу-сату шартын жасаймыз",
                                     "алдын ала келісімшарт бойынша рәсімдейміз", "алдын ала шартқа қол қоямыз",
                                     "алдымен алдын ала келісімшарт, негізгісі үй тапсырылғаннан кейін",
                                     "сату алдын ала шарт арқылы жүргізіледі", "алдын ала келісімшарт нотариус арқылы"],
    ("preliminary_contract", "mixed"): ["алдын ала келісімшарт, оформление быстро", "предварительный договор жасаймыз",
                                        "алдын ала договор подписываем сразу", "предварительный ДКП, құжаттар дайын",
                                        "оформление алдын ала шартпен", "предварительный договор купли-продажи бойынша"],
    ("direct_installment", "ru"): ["рассрочка от застройщика без банка на {n} месяцев",
                                   "оплата напрямую застройщику частями",
                                   "беспроцентная рассрочка напрямую от компании-застройщика",
                                   "платите застройщику в рассрочку {n} мес., без банков",
                                   "рассрочка на {n} месяцев прямо от застройщика",
                                   "внутренняя рассрочка застройщика, без процентов"],
    ("direct_installment", "kk"): ["құрылыс салушыдан тікелей бөліп төлеу, банксыз",
                                   "құрылыс салушыға {n} айға бөліп төлейсіз", "банксыз, компанияға тікелей бөліп төлеу",
                                   "салушы компанияның өзінен пайызсыз бөліп төлеу",
                                   "төлемді тікелей құрылыс компаниясына {n} ай бойы бөліп төлейсіз",
                                   "құрылыс салушының ішкі бөліп төлеуі, банк қажет емес"],
    ("direct_installment", "mixed"): ["рассрочка құрылыс салушыдан, банксыз", "бөліп төлеу напрямую застройщику",
                                      "рассрочка {n} ай, без банка", "застройщиктен рассрочка, пайызсыз",
                                      "банксыз рассрочка от застройщика", "құрылыс салушыға напрямую рассрочка {n} мес"],
    ("share_scheme", "ru"): ["вход через паевой взнос в ЖСК", "оформляем инвестиционный договор",
                             "долевое участие через ТОО", "вступление в жилищно-строительный кооператив, паевые взносы",
                             "заключаем инвестиционный договор с компанией", "участие через ТОО по долевой схеме"],
    ("share_scheme", "kk"): ["пай жарнасы арқылы ТҚК-ға кіру", "инвестициялық шарт жасаймыз", "ЖШС арқылы үлестік қатысу",
                             "тұрғын үй-құрылыс кооперативіне пай жарнасымен кіресіз",
                             "компаниямен инвестициялық келісімшарт жасалады", "ЖШС арқылы үлес қосу схемасы"],
    ("share_scheme", "mixed"): ["паевой взнос ТҚК-ға", "инвестиционный договор жасаймыз", "ЖШС арқылы долевое участие",
                                "ЖСК пай жарнасы арқылы", "инвестициялық договор с компанией", "долевое участие через ЖШС"],
    # без признака: отрицания, предупреждения, банковские продукты
    ("negation", "ru"): ["Бронь не берём, деньги только по ДДУ на счёт", "Никаких предварительных договоров — только ДДУ",
                         "Запись на просмотр бесплатная", "Осторожно: предварительные договоры незаконны, у нас всё по закону",
                         "Ипотека через банк-партнёр", "Деньги до регистрации ДДУ не принимаем"],
    ("negation", "kk"): ["Бронь алмаймыз, ақша тек ҮҚШ бойынша", "Алдын ала шарт жасамаймыз",
                         "Көруге тегін жазыламыз", "Абай болыңыз: алдын ала шарттар заңсыз, бізде бәрі заң бойынша",
                         "Банк арқылы ипотека бар", "ҮҚШ тіркелгенге дейін ақша алмаймыз"],
    ("negation", "mixed"): ["Бронь алмаймыз, только ДДУ", "Предварительный договор жасамаймыз", "Просмотр тегін",
                            "Ипотека банк арқылы", "ДДУ тіркелмейінше деньги не берём", "Бронь бесплатно, ақша алмаймыз"],
    ("ddu", "ru"): ["Продажа по договору долевого участия", "Оформление по ДДУ", "Договор о долевом участии",
                    "Только ДДУ", "Сделка по ДДУ с регистрацией", "Покупка по договору о долевом участии"],
    ("ddu", "kk"): ["Үлестік қатысу шарты бойынша сатылады", "ҮҚШ бойынша рәсімдеу", "Үлестік қатысу туралы шарт",
                    "Тек ҮҚШ", "ҮҚШ тіркеумен", "Үлестік қатысу шартымен сатып алу"],
    ("ddu", "mixed"): ["ДДУ бойынша оформление", "ҮҚШ, договор долевого участия", "Только ҮҚШ",
                       "ДДУ арқылы", "Оформление ҮҚШ бойынша", "ДДУ, тіркеу бар"],
    ("guarantee", "ru"): ["Строительство под гарантией Единого оператора", "Есть гарантия Единого оператора",
                          "Объект с гарантией Единого оператора жилищного строительства"],
    ("guarantee", "kk"): ["Бірыңғай оператордың кепілдігімен салынуда", "Бірыңғай оператор кепілдігі бар",
                          "Тұрғын үй құрылысының бірыңғай операторы кепілдік берген"],
    ("guarantee", "mixed"): ["Гарантия Бірыңғай оператора", "Бірыңғай оператор гарантиясы есть", "Кепілдік Единого оператора"],
}

ROOMS_RU = {1: "1-комнатная", 2: "2-комнатная", 3: "3-комнатная", 4: "4-комнатная"}


def fmt(n: int) -> str:
    return f"{n:,}".replace(",", " ")


@dataclass
class Spec:
    case: str
    obj: str                  # "match" | "ambiguous" | "vague" | "notfound"
    cx: str | None = None
    schemes: list[str] = field(default_factory=list)
    price: str = "full"       # full | anomaly | deposit | monthly | none | booking | exact75 | below75 | deposit3m
    devmis: bool = False
    negation: bool = False
    ddu: bool = False
    guarantee: bool = False
    date_window: tuple[str, str] = ("2026-08-03", "2026-11-27")
    note: str = ""


class Builder:
    def __init__(self, split: str, seed: int):
        self.split = split
        self.rnd = random.Random(seed)

    def phrase(self, kind: str, lang: str, **kw) -> str:
        variants = P[(kind, lang)]
        pool = [v for i, v in enumerate(variants) if (i % 3 == 2) == (self.split == "val")]
        return self.rnd.choice(pool).format(**kw)

    def date(self, lo: str, hi: str) -> str:
        a, b = date.fromisoformat(lo), date.fromisoformat(hi)
        return (a + timedelta(days=self.rnd.randint(0, (b - a).days))).isoformat()

    def obj_phrase(self, spec: Spec, lang: str) -> tuple[str, str | None, str | None]:
        """Текст про объект, address_raw, district_id."""
        r = self.rnd
        if spec.obj in ("match", "ambiguous"):
            c = CX[spec.cx]
            with_bld = spec.obj == "match" and c.bld_ru is not None
            if lang == "ru":
                name = r.choice(c.ru + (c.lat if r.random() < 0.3 else []))
                if not name.startswith("ЖК"):
                    name = "ЖК " + name
                parts = [name]
                if with_bld:
                    parts.append(c.bld_ru)
                if c.mkr:
                    parts.append(f"{c.mkr} мкр.")
                addr = ", ".join(p for p in [f"{c.mkr} мкр." if c.mkr else None, name, c.bld_ru if with_bld else None] if p)
            elif lang == "kk":
                name = r.choice(c.kk)
                parts = [name]
                if with_bld:
                    parts.append(c.bld_kk)
                if c.mkr:
                    parts.append(f"{c.mkr} шағын аудан")
                addr = ", ".join(p for p in [f"{c.mkr} шағын аудан" if c.mkr else None, name, c.bld_kk if with_bld else None] if p)
            else:
                name = r.choice(c.lat) + " ЖК"
                parts = [name]
                if with_bld:
                    parts.append(c.bld_kk)
                if c.mkr:
                    parts.append(f"{c.mkr} мкр")
                addr = ", ".join(p for p in [f"{c.mkr} мкр" if c.mkr else None, name, c.bld_kk if with_bld else None] if p)
            if spec.cx in ("premier", "dostyq"):  # у реальных записей адрес — номер дома
                house = {"premier": "84", "dostyq": "21"}[spec.cx]
                parts.append({"ru": f"дом {house}", "kk": f"{house} үй", "mixed": f"дом {house}"}[lang])
                addr += f", {house}"
            joined = ", ".join(parts)
            return joined + ("" if joined.endswith(".") else "."), addr, c.district
        if spec.obj == "notfound":
            name, mkr, house = r.choice([("Демо Арман", "30", "7"), ("Демо Самал", "30", "15"),
                                         ("Демо Бейбітшілік", "30", "12"), ("Демо Нұр Ата", "30", "3")])
            text = {"ru": f"ЖК {name}, {mkr} мкр., дом {house}.",
                    "kk": f"{name} ТК, {mkr} шағын аудан, {house} үй.",
                    "mixed": f"{name} ЖК, {mkr} мкр, {house} үй."}[lang]
            return text, f"{mkr} мкр., дом {house}, {name}", f"aktau-{mkr}"
        # vague
        text, addr, dist = r.choice([
            ({"ru": "Вторая башня, новый дом.", "kk": "Екінші мұнара, жаңа үй.", "mixed": "Вторая башня, жаңа үй."}, None, None),
            ({"ru": "32А мкр, новый дом у моря.", "kk": "32А шағын аудан, теңіз жағасындағы жаңа үй.",
              "mixed": "32А мкр, теңіз жағасында новый дом."}, "32А мкр", "aktau-32A"),
            ({"ru": "Новостройка в центре, сдача скоро.", "kk": "Орталықтағы жаңа үй, жақында тапсырылады.",
              "mixed": "Новостройка орталықта, сдача скоро."}, None, None),
        ])
        return text[lang], addr, dist

    def build(self, spec: Spec, lang: str, lid: str) -> tuple[dict, dict]:
        r = self.rnd
        d = self.date(*spec.date_window)
        month = d[:7]
        obj, addr, dist = self.obj_phrase(spec, lang)
        median = MEDIANS.get(dist or "") if dist else None
        area = r.choice([38, 42, 45, 50, 55, 62, 68, 74, 85, 96])
        rooms = 1 if area < 45 else 2 if area < 65 else 3 if area < 90 else 4
        sentences = [obj]
        evidence: list[dict] = []
        flags: list[str] = []

        # описание квартиры
        sentences.append({"ru": f"{ROOMS_RU[rooms]} квартира, {area} м².",
                          "kk": f"{rooms} бөлмелі пәтер, {area} м².",
                          "mixed": f"{rooms} бөлмелі квартира, {area} м²."}[lang])

        # цена
        price_kzt: int | None = None
        price_kind = "unknown"
        base = median or 400000
        if spec.price in ("full", "anomaly", "exact75", "below75"):
            if spec.price == "exact75":
                area, price_kzt = 50, 15_000_000
            elif spec.price == "below75":
                area, price_kzt = 50, 14_900_000
            else:
                ratio = r.uniform(0.55, 0.72) if spec.price == "anomaly" else r.uniform(0.82, 1.25)
                price_kzt = int(round(base * ratio * area, -5))
            if spec.price in ("exact75", "below75"):
                sentences[-1] = {"ru": f"2-комнатная квартира, {area} м².", "kk": f"2 бөлмелі пәтер, {area} м².",
                                 "mixed": f"2 бөлмелі квартира, {area} м²."}[lang]
            sentences.append({"ru": f"Полная цена {fmt(price_kzt)} тенге.", "kk": f"Толық бағасы {fmt(price_kzt)} теңге.",
                              "mixed": f"Толық бағасы {fmt(price_kzt)} тенге."}[lang])
            price_kind = "full"
        elif spec.price in ("deposit", "deposit3m"):
            price_kzt = 3_000_000 if spec.price == "deposit3m" else int(round(base * area * r.uniform(0.15, 0.3), -5))
            sentences.append({"ru": f"Первый взнос {fmt(price_kzt)} тенге, остальное по графику.",
                              "kk": f"Алғашқы жарна {fmt(price_kzt)} теңге, қалғаны кесте бойынша.",
                              "mixed": f"Первый взнос {fmt(price_kzt)} теңге, қалғаны по графику."}[lang])
            price_kind = "deposit"
        elif spec.price == "monthly":
            price_kzt = r.choice([150_000, 180_000, 220_000, 250_000])
            sentences.append({"ru": f"Ежемесячный платёж от {fmt(price_kzt)} тенге по ипотеке банка.",
                              "kk": f"Банк ипотекасы бойынша ай сайынғы төлем {fmt(price_kzt)} теңгеден.",
                              "mixed": f"Ай сайынғы платёж {fmt(price_kzt)} тг, банк ипотекасы."}[lang])
            price_kind = "monthly"

        # схемы оплаты
        amt = fmt(r.choice([100_000, 200_000, 300_000, 500_000, 1_000_000]))
        for s in spec.schemes:
            ph = self.phrase(s, lang, amt=amt, n=r.choice([12, 18, 24, 36]))
            sentences.append(ph[0].upper() + ph[1:] + ".")
            quote = ph[0].upper() + ph[1:]
            evidence.append({"flag": s, "type": "text", "quote": quote})
            flags.append(s)
            if s == "early_booking" and spec.price == "booking":
                price_kzt = int(amt.replace(" ", ""))
                price_kind = "unknown"
        if spec.price == "booking" and "early_booking" not in spec.schemes:
            raise ValueError(spec)

        if spec.guarantee:
            sentences.append(self.phrase("guarantee", lang) + ".")
        if spec.ddu:
            sentences.append(self.phrase("ddu", lang) + ".")
        if spec.negation:
            sentences.append(self.phrase("negation", lang) + ".")
        if spec.devmis:
            dev = r.choice(FOREIGN_DEV["kk" if lang == "kk" else "ru"])
            q = {"ru": f"Застройщик {dev}", "kk": f"Құрылыс салушы — {dev}", "mixed": f"Застройщик — {dev}"}[lang]
            sentences.append(q + ".")
            evidence.append({"flag": "developer_mismatch", "type": "text", "quote": q})
        sentences.append(r.choice([
            {"ru": "Звоните: <phone>.", "kk": "Хабарласыңыз: <phone>.", "mixed": "Звоните, хабарласыңыз: <phone>."},
            {"ru": "Менеджер <name>, <phone>.", "kk": "Менеджер <name>, <phone>.", "mixed": "Менеджер <name>, <phone>."},
            {"ru": "Подробнее: <url>", "kk": "Толығырақ: <url>", "mixed": "Подробнее: <url>"},
            {"ru": "Вид на море.", "kk": "Терезеден теңіз көрінеді.", "mixed": "Вид на море, теңіз көрінеді."},
        ])[lang])

        text = " ".join(sentences)
        listing = {"listing_id": lid, "source": "synthetic", "date": d, "text": text,
                   "price_kzt": price_kzt, "area_m2": area,
                   "address_raw": addr, "district_id": dist}
        label = self.gold(spec, listing, flags, evidence, price_kind, median, month)
        label["lang"] = lang
        label["case"] = spec.case
        if spec.note:
            label["note"] = spec.note
        return listing, label

    # ------------------------------------------------------------ правила раздела 4 ТЗ
    def gold(self, spec: Spec, l: dict, flags: list[str], evidence: list[dict], price_kind: str,
             median: int | None, month: str) -> dict:
        schemes = [f for f in flags if f in ("preliminary_contract", "early_booking", "direct_installment", "share_scheme")]
        complex_id = None
        status = "unknown"
        basis = "unknown"
        basis_ref = ""
        if spec.obj == "match":
            c = CX[spec.cx]
            complex_id = c.complex_id
            match_status = "matched"
            status = c.status
            if c.real:
                row = REAL_ROWS[c.complex_id]
                basis, basis_ref = row["basis_status"], row["source_ref"]
                status = row["construction_status"]
            else:
                found = basis_at(c, l["date"])
                basis, basis_ref = found if found else ("unknown", "")
                basis_ref = next(r["source_ref"] for r in SYN_ROWS
                                 if r["complex_id"] == c.complex_id and r["basis_status"] == basis
                                 and (not r["valid_from"] or r["valid_from"] <= l["date"])
                                 and (not r["valid_to"] or l["date"] < r["valid_to"])) if found else ""
        elif spec.obj == "notfound":
            match_status = "not_found"
        else:
            match_status = "insufficient_data"

        scope = {"completed": "completed", "building": "pre_completion", "problem": "pre_completion"}.get(status, "unknown")
        out_flags: list[str] = []
        ev: list[dict] = []

        if match_status == "not_found":
            out_flags.append("unknown_object")
            ev.append({"flag": "unknown_object", "type": "lookup",
                       "keys": {"name": l["address_raw"].split(", ")[-1], "address": ", ".join(l["address_raw"].split(", ")[:-1])},
                       "match_status": "not_found", "registry_date": LOOKUP_DATE})

        if scope == "completed":
            out_flags.append("completed")
            ev.append({"flag": "completed", "type": "registry", "complex_id": complex_id, "source_ref": basis_ref or CX[spec.cx].source_ref,
                       "field": "construction_status", "value": "completed"})
        if match_status == "matched" and basis == "confirmed_absent":
            out_flags.append("no_permit")
            ev.append({"flag": "no_permit", "type": "registry", "complex_id": complex_id, "source_ref": basis_ref,
                       "field": "basis_status", "value": "confirmed_absent"})

        # схемы оплаты действуют только до ввода дома
        if scope != "completed":
            for e in evidence:
                if e["flag"] in schemes:
                    out_flags.append(e["flag"])
                    ev.append(e)

        if spec.devmis and match_status == "matched":
            c = CX[spec.cx]
            out_flags.append("developer_mismatch")
            ev.append({"flag": "developer_mismatch", "type": "registry", "complex_id": complex_id,
                       "source_ref": basis_ref, "field": "developer", "value": c.developer})
            ev.extend(e for e in evidence if e["flag"] == "developer_mismatch")

        if price_kind == "full" and median and l["price_kzt"] and l["area_m2"]:
            if l["price_kzt"] / l["area_m2"] < 0.75 * median:
                out_flags.append("price_anomaly")
                ev.append({"flag": "price_anomaly", "type": "calculation", "price_kzt": l["price_kzt"],
                           "area_m2": l["area_m2"], "median_kzt_m2": median, "district_id": l["district_id"], "month": month})

        has = set(out_flags)
        independent = has & {"developer_mismatch", "price_anomaly"}
        if scope == "completed":
            risk = "yellow" if independent else "not_applicable"
        elif scope == "pre_completion" and status == "building" and "no_permit" in has and has & set(schemes):
            risk = "red"
        elif independent or status == "problem" or "no_permit" in has or (status == "building" and has & set(schemes)):
            risk = "yellow"
        elif match_status != "matched" or scope == "unknown" or basis not in ("permit", "guarantee"):
            risk = "insufficient_data"
        else:
            risk = "green"

        order = ["no_permit", "unknown_object", "preliminary_contract", "early_booking", "direct_installment",
                 "share_scheme", "developer_mismatch", "price_anomaly", "completed"]
        return {"listing_id": l["listing_id"], "complex_id": complex_id, "match_status": match_status,
                "construction_scope": scope, "price_kind": price_kind,
                "flags": sorted(dict.fromkeys(out_flags), key=order.index), "risk": risk, "evidence": ev}


# ---------------------------------------------------------------- план выборки

SCHEMES = ["early_booking", "preliminary_contract", "direct_installment", "share_scheme"]


def plan() -> list[tuple[Spec | callable, int, int]]:
    def rot(i):  # циклический выбор схемы
        return SCHEMES[i % 4]

    return [
        # --- red
        (lambda i: Spec("red_booking", "match", ["shuaq1", "zhuldyz1", "zhuldyz2"][i % 3], ["early_booking"],
                        price="booking" if i % 2 else "full"), 6, 3),
        (lambda i: Spec("red_preliminary", "match", ["zhuldyz1", "shuaq1"][i % 2], ["preliminary_contract"]), 4, 2),
        (lambda i: Spec("red_direct", "match", ["zhuldyz2", "shuaq1"][i % 2], ["direct_installment"], price="none"), 4, 2),
        (lambda i: Spec("red_share", "match", ["shuaq1", "zhuldyz1"][i % 2], ["share_scheme"]), 4, 2),
        (lambda i: Spec("red_multi", "match", ["zhuldyz1", "zhuldyz2", "shuaq1"][i % 3],
                        [rot(i), rot(i + 1)]), 3, 2),
        (lambda i: Spec("red_period_before_permit", "match", "tan", ["early_booking"],
                        date_window=("2026-08-03", "2026-09-30"),
                        note="запись SYN-R12 confirmed_absent действует до 01.10.2026"), 1, 1),
        # --- yellow
        (lambda i: Spec("yellow_no_permit_only", "match", ["shuaq1", "zhuldyz2"][i % 2], negation=i % 2 == 0,
                        note="no_permit без схемы оплаты → yellow"), 3, 2),
        (lambda i: Spec("yellow_scheme_with_permit", "match", ["shuaq2", "zhag_a", "zhag_b"][i % 3], [rot(i + 2)],
                        note="строящийся корпус с основанием + схема оплаты → yellow"), 5, 2),
        (lambda i: Spec("yellow_scheme_unknown_basis", "match", "orman", [rot(i + 1)]), 4, 2),
        (lambda i: Spec("yellow_problem", "match", "qainar", [rot(i + 3)] if i % 2 else []), 3, 2),
        (lambda i: Spec("yellow_price_anomaly", "match", ["zhag_b", "shuaq2", "zhag_a"][i % 3], price="anomaly",
                        ddu=True), 3, 1),
        (lambda i: Spec("yellow_below_75_control", "match", "zhag_b", price="below75", ddu=True,
                        note="Приложение А: 14,9 млн / 50 м² < 75% медианы 400 тыс."), 1, 1),
        (lambda i: Spec("yellow_developer_mismatch_building", "match", ["zhag_a", "shuaq2", "zhag_b"][i % 3],
                        devmis=True, ddu=True), 3, 2),
        (lambda i: Spec("yellow_completed_developer_mismatch", "match", ["sapar1", "sapar2"][i % 2], devmis=True,
                        note="Приложение А: введённый корпус + другой застройщик"), 3, 2),
        (lambda i: Spec("yellow_completed_price_anomaly", "match", ["sapar2", "sapar1"][i % 2], price="anomaly"), 2, 1),
        (lambda i: Spec("yellow_period_after_permit", "match", "tan", ["early_booking"],
                        date_window=("2026-10-01", "2026-11-27"),
                        note="с 01.10.2026 действует запись SYN-R13 permit: схема без no_permit → yellow"), 1, 1),
        (lambda i: Spec("yellow_not_found_price_anomaly", "notfound", price="anomaly",
                        note="спорный: объект не найден, но ценовая аномалия — независимый повод для yellow"), 1, 1),
        # --- green
        (lambda i: Spec("green_permit_ddu", "match", ["shuaq2", "zhag_b"][i % 2], ddu=True), 5, 2),
        (lambda i: Spec("green_guarantee_ddu", "match", "zhag_a", ddu=True, guarantee=True,
                        note="Приложение А: гарантия учитывается наравне с разрешением"), 4, 2),
        (lambda i: Spec("green_deposit", "match", ["zhag_b", "shuaq2"][i % 2],
                        price="deposit3m" if i == 0 else "deposit", ddu=True,
                        note="Приложение А: в карточке первый взнос → price_kind=deposit, цена не считается"), 3, 1),
        (lambda i: Spec("green_exact_75_control", "match", "zhag_b", price="exact75", ddu=True,
                        note="Приложение А: ровно 75% медианы — признака нет"), 1, 1),
        (lambda i: Spec("green_negation", "match", ["zhag_a", "shuaq2", "zhag_b"][i % 3], negation=True, ddu=True,
                        note="отрицание/предупреждение не даёт признака"), 4, 2),
        (lambda i: Spec("green_monthly", "match", ["zhag_b", "zhag_a"][i % 2], price="monthly", ddu=True), 2, 1),
        (lambda i: Spec("green_real_permit", "match", ["premier", "dostyq"][i % 2], ddu=True,
                        price="full" if i % 2 == 0 else "none",
                        note="реальный ЖК; основание из записи прокуратуры от 04.11.2024 — актуальность на 2026 не проверена"), 2, 1),
        # --- insufficient_data
        (lambda i: Spec("insufficient_vague_booking", "vague", schemes=["early_booking"], price="none",
                        note="Приложение А: «вторая башня, внесите бронь» → early_booking + insufficient_data"), 4, 2),
        (lambda i: Spec("insufficient_vague", "vague", price="full" if i % 2 else "none"), 3, 1),
        (lambda i: Spec("insufficient_ambiguous_building", "ambiguous", ["shuaq1", "zhag_a"][i % 2],
                        schemes=["early_booking"] if i == 1 else [],
                        note="несколько корпусов-кандидатов, корпус не указан → complex_id=null"), 3, 2),
        (lambda i: Spec("not_found", "notfound", price="full" if i % 2 else "none",
                        note="Приложение А: название и адрес есть, совпадения нет → unknown_object"), 4, 2),
        (lambda i: Spec("not_found_with_scheme", "notfound", schemes=[rot(i)], price="none"), 2, 1),
        (lambda i: Spec("insufficient_unknown_basis", "match", "orman", ddu=i % 2 == 0), 3, 1),
        (lambda i: Spec("insufficient_real_unknown", "match", ["terranova", "batys", "aqtas", "yrys"][i % 4],
                        price="none",
                        note="реальный ЖК: в реестре статусы unknown, корпус не указан → требуется уточнение"), 4, 2),
        # --- not_applicable
        (lambda i: Spec("not_applicable_completed", "match", ["sapar1", "sapar2"][i % 2],
                        price="full" if i % 2 == 0 else "none"), 5, 2),
        (lambda i: Spec("not_applicable_completed_bank", "match", ["sapar2", "sapar1"][i % 2], negation=True,
                        note="банковская ипотека/отрицание в сданном доме"), 2, 1),
    ]


LANG_CYCLE = ["ru", "kk", "ru", "mixed", "kk", "ru"]


def main() -> int:
    global REAL_ROWS, SYN_ROWS
    REAL_ROWS = real_registry()
    SYN_ROWS = registry_rows()

    with (DATA / "registry_synthetic.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=REG_FIELDS)
        w.writeheader()
        w.writerows(SYN_ROWS)

    with (DATA / "market_prices_synthetic.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["district_id", "month", "median_kzt_m2", "period_start", "period_end",
                                          "n_obs", "method"])
        w.writeheader()
        for dist, med in MEDIANS.items():
            for m in MEDIAN_MONTHS:
                y, mm = map(int, m.split("-"))
                ps = f"{y - 1:04d}-{mm:02d}"
                pe = f"{y if mm > 1 else y - 1:04d}-{(mm - 2) % 12 + 1:02d}"
                w.writerow({"district_id": dist, "month": m, "median_kzt_m2": med, "period_start": ps,
                            "period_end": pe, "n_obs": 30, "method": "synthetic: учебная медиана для разметки, не рыночные данные"})

    for split, seed in (("train", 2026), ("val", 7)):
        b = Builder(split, seed)
        listings, labels = [], []
        k = 0
        if split == "train":  # учебный пример DEMO-01 из ТЗ 5.2 — дословно
            l = {"listing_id": "DEMO-01", "source": "synthetic", "date": "2026-11-27",
                 "text": "ЖК Демо, корпус 1: бронь за 500 000 тенге", "price_kzt": 500000, "area_m2": None,
                 "address_raw": None, "district_id": None}
            lab = {"listing_id": "DEMO-01", "complex_id": "DEMO-C1", "match_status": "matched",
                   "construction_scope": "pre_completion", "price_kind": "unknown",
                   "flags": ["no_permit", "early_booking"], "risk": "red",
                   "evidence": [{"flag": "early_booking", "type": "text", "quote": "бронь за 500 000 тенге"},
                                {"flag": "no_permit", "type": "registry", "complex_id": "DEMO-C1",
                                 "source_ref": "DEMO-R1", "field": "basis_status", "value": "confirmed_absent"}],
                   "lang": "ru", "case": "demo_01_from_brief", "note": "дословный пример ТЗ 5.2"}
            listings.append(l)
            labels.append(lab)
        prefix = "TR" if split == "train" else "VA"
        for make, n_train, n_val in plan():
            n = n_train if split == "train" else n_val
            for i in range(n):
                lang = LANG_CYCLE[k % len(LANG_CYCLE)]
                k += 1
                lid = f"{prefix}-{len(listings) + 1:03d}"
                l, lab = b.build(make(i), lang, lid)
                listings.append(l)
                labels.append(lab)
        for name, rows in ((f"listings_{split}.jsonl", listings), (f"labels_{split}.jsonl", labels)):
            with (DATA / name).open("w", encoding="utf-8", newline="\n") as f:
                for row in rows:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(split, len(listings))
    return 0


REAL_ROWS: dict[str, dict] = {}
SYN_ROWS: list[dict] = []

if __name__ == "__main__":
    raise SystemExit(main())
