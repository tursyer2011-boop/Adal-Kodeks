"""Советы покупателю на русском и казахском: короткое пояснение и 3–5 вопросов продавцу (шаблоны)."""

from __future__ import annotations

from .risk import COMPLETED_MESSAGE_KK, COMPLETED_MESSAGE_RU

Q = {
    "name": ("Как называется ЖК?", "ТК қалай аталады?"),
    "address": ("Каков точный адрес дома?", "Үйдің нақты мекенжайы қандай?"),
    "building": ("Какой номер корпуса или очереди?", "Корпус немесе кезек нөмірі қандай?"),
    "basis": ("Каким документом подтверждено право принимать деньги дольщиков: разрешением акимата или гарантией Единого оператора?",
              "Үлескерлердің ақшасын қабылдау құқығын қандай құжат растайды: әкімдік рұқсаты ма, әлде Бірыңғай оператор кепілдігі ме?"),
    "contract": ("Какой договор вам предлагают подписать?", "Сізге қандай шартқа қол қою ұсынылады?"),
    "prelim": ("Почему предлагают предварительный договор, а не договор о долевом участии?",
               "Неліктен үлестік қатысу шарты емес, алдын ала шарт ұсынылады?"),
    "booking": ("За что и на чей счёт вносится бронь или задаток?", "Бронь немесе кепілпұл не үшін және кімнің шотына төленеді?"),
    "direct": ("Кому именно перечисляются платежи по рассрочке?", "Бөліп төлеу бойынша төлемдер нақты кімге аударылады?"),
    "share": ("Почему предлагают паевую или инвестиционную схему вместо договора о долевом участии?",
              "Неліктен үлестік қатысу шартының орнына пайлық немесе инвестициялық схема ұсынылады?"),
    "price": ("Это полная цена квартиры и почему она ниже средней по району?",
              "Бұл пәтердің толық бағасы ма және неліктен ол аудан бойынша орташадан төмен?"),
    "full_price": ("Какова полная цена квартиры?", "Пәтердің толық бағасы қанша?"),
    "developer": ("Почему в объявлении указан другой застройщик и кто продаёт квартиру?",
                  "Неліктен хабарландыруда басқа құрылыс салушы көрсетілген және пәтерді кім сатады?"),
    "bin": ("Кто застройщик и какой у него БИН?", "Құрылыс салушы кім және оның БСН-і қандай?"),
    "status": ("Каков текущий статус строительства и срок ввода дома?", "Құрылыстың қазіргі жағдайы және үйді пайдалануға беру мерзімі қандай?"),
    "account": ("На какой счёт вносятся деньги по договору?", "Шарт бойынша ақша қай шотқа енгізіледі?"),
    "title": ("Есть ли у продавца правоустанавливающий документ на квартиру?", "Сатушыда пәтерге құқық белгілейтін құжат бар ма?"),
    "encumbrance": ("Нет ли обременений на квартире?", "Пәтерде ауыртпалық жоқ па?"),
    "same_building": ("Совпадает ли номер корпуса в договоре с объявлением?", "Шарттағы корпус нөмірі хабарландырумен сәйкес келе ме?"),
}

MISSING = {
    "complex_name": ("название ЖК", "ТК атауы"),
    "address": ("точный адрес дома", "үйдің нақты мекенжайы"),
    "building": ("номер корпуса или очереди", "корпус немесе кезек нөмірі"),
    "basis": ("подтверждённое основание привлечения денег", "ақша тартудың расталған негізі"),
    "stage": ("стадия строительства по реестру", "тізілім бойынша құрылыс кезеңі"),
}

SCHEME_NAMES = {
    "preliminary_contract": ("предварительный договор", "алдын ала шарт"),
    "early_booking": ("платную бронь", "ақылы бронь"),
    "direct_installment": ("рассрочку напрямую застройщику", "құрылыс салушыға тікелей бөліп төлеу"),
    "share_scheme": ("паевую или инвестиционную схему", "пайлық немесе инвестициялық схема"),
}


def _join(items: list[str], lang: str) -> str:
    if len(items) <= 1:
        return "".join(items)
    sep = " и " if lang == "ru" else " және "
    return ", ".join(items[:-1]) + sep + items[-1]


def build_advice(*, risk: str, flags: set[str], match_status: str, construction_status: str,
                 basis_status: str, missing: list[str]) -> tuple[str, str]:
    schemes = [f for f in SCHEME_NAMES if f in flags]
    ru: list[str] = []
    kk: list[str] = []
    q: list[str] = []

    if risk == "not_applicable" or (match_status == "matched" and construction_status == "completed"):
        ru.append(COMPLETED_MESSAGE_RU)
        kk.append(COMPLETED_MESSAGE_KK)
        if "developer_mismatch" in flags:
            ru.append("Но застройщик в объявлении не совпадает с реестром.")
            kk.append("Бірақ хабарландырудағы құрылыс салушы тізілімге сәйкес келмейді.")
            q.append("developer")
        if "price_anomaly" in flags:
            ru.append("Цена за м² ниже 75% медианы района.")
            kk.append("1 м² бағасы аудан медианасының 75%-ынан төмен.")
            q.append("price")
        q += ["title", "encumbrance", "address"]

    elif risk == "red":
        ru.append("По записи реестра на дату объявления у корпуса нет основания для привлечения денег дольщиков, "
                  f"а продавец предлагает {_join([SCHEME_NAMES[s][0] for s in schemes], 'ru')}.")
        kk.append("Хабарландыру күніндегі тізілім жазбасы бойынша корпуста үлескерлердің ақшасын тартуға негіз жоқ, "
                  f"ал сатушы {_join([SCHEME_NAMES[s][1] for s in schemes], 'kk')} ұсынады.")
        q += ["basis", "address"] + [{"preliminary_contract": "prelim", "early_booking": "booking",
                                      "direct_installment": "direct", "share_scheme": "share"}[s] for s in schemes]
        q.append("contract")

    elif risk == "yellow":
        reasons_ru, reasons_kk = [], []
        if "no_permit" in flags:
            reasons_ru.append("по реестру нет основания для привлечения денег")
            reasons_kk.append("тізілім бойынша ақша тартуға негіз жоқ")
            q.append("basis")
        if construction_status == "problem" and match_status == "matched":
            reasons_ru.append("объект отмечен в реестре как проблемный")
            reasons_kk.append("нысан тізілімде проблемалы деп белгіленген")
            q.append("status")
        if schemes:
            reasons_ru.append("продавец предлагает " + _join([SCHEME_NAMES[s][0] for s in schemes], "ru"))
            reasons_kk.append("сатушы " + _join([SCHEME_NAMES[s][1] for s in schemes], "kk") + " ұсынады")
            q += [{"preliminary_contract": "prelim", "early_booking": "booking", "direct_installment": "direct",
                   "share_scheme": "share"}[s] for s in schemes]
        if "developer_mismatch" in flags:
            reasons_ru.append("застройщик в объявлении не совпадает с реестром")
            reasons_kk.append("хабарландырудағы құрылыс салушы тізілімге сәйкес келмейді")
            q.append("developer")
        if "price_anomaly" in flags:
            reasons_ru.append("цена за м² ниже 75% медианы района")
            reasons_kk.append("1 м² бағасы аудан медианасының 75%-ынан төмен")
            q.append("price")
        if "unknown_object" in flags:
            reasons_ru.append("объект не найден в реестре")
            reasons_kk.append("нысан тізілімнен табылмады")
            q += ["building", "bin"]
        ru.append("Стоит проверить до любых платежей: " + "; ".join(reasons_ru) + ".")
        kk.append("Кез келген төлемге дейін тексерген жөн: " + "; ".join(reasons_kk) + ".")
        q += ["basis", "contract", "account"]

    elif risk == "insufficient_data":
        need = list(missing)
        if match_status == "matched":
            if basis_status not in ("permit", "guarantee", "confirmed_absent"):
                need.append("basis")
            if construction_status == "unknown":
                need.append("stage")
        if not need:
            need = ["basis"]
        lead_ru = "Объект с такими реквизитами не найден в реестре. " if match_status == "not_found" else ""
        lead_kk = "Мұндай деректемелері бар нысан тізілімнен табылмады. " if match_status == "not_found" else ""
        ru.append(lead_ru + "Не удалось однозначно проверить объявление: не хватает сведений — "
                  + _join([MISSING[m][0] for m in need], "ru") + ".")
        kk.append(lead_kk + "Хабарландыруды біржақты тексеру мүмкін болмады: мәліметтер жетіспейді — "
                  + _join([MISSING[m][1] for m in need], "kk") + ".")
        mapping = {"complex_name": "name", "address": "address", "building": "building", "basis": "basis",
                   "stage": "status"}
        q += [mapping[m] for m in need]
        if match_status == "not_found":
            q.append("bin")
        q += [{"preliminary_contract": "prelim", "early_booking": "booking", "direct_installment": "direct",
               "share_scheme": "share"}[s] for s in schemes]
        q += ["contract", "basis"]

    else:  # green
        ru.append("По реестру корпус строится, основание для привлечения денег подтверждено, признаков риска в тексте нет. "
                  "Зелёный результат не заменяет проверку конкретной сделки.")
        kk.append("Тізілім бойынша корпус салынып жатыр, ақша тарту негізі расталған, мәтінде тәуекел белгілері жоқ. "
                  "Жасыл нәтиже нақты мәмілені тексеруді алмастырмайды.")
        q += ["same_building", "contract", "account"]

    keys = list(dict.fromkeys(q))
    for extra in ("contract", "basis", "address", "account"):
        if len(keys) >= 3:
            break
        if extra not in keys:
            keys.append(extra)
    keys = keys[:5]
    ru_text = " ".join(ru + [Q[k][0] for k in keys])
    kk_text = " ".join(kk + [Q[k][1] for k in keys])
    return ru_text, kk_text
