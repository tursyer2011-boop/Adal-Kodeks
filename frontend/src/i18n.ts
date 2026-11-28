// Все тексты интерфейса: RU / KK / EN.
import type { Flag, MissingKey, Risk } from './types'

export type Lang = 'ru' | 'kk' | 'en'
export const LANGS: Lang[] = ['ru', 'kk', 'en']
export const LANG_LABELS: Record<Lang, string> = { ru: 'RU', kk: 'KK', en: 'EN' }

export type CodexKey =
  | 'identified'
  | 'not_completed'
  | 'basis'
  | 'no_preliminary'
  | 'no_booking'
  | 'no_direct'
  | 'no_share'
  | 'developer_match'
  | 'price_ok'

const ru = {
  appName: 'Adal Kodeks',
  tagline: 'Проверка объявлений о новостройках Актау',
  nav: { check: 'Проверка', specialist: 'Специалист', errors: 'Ошибки', about: 'Как это работает' },
  langSwitch: 'Язык интерфейса',
  demoBadge: 'демо-данные',

  home: {
    title: 'Проверьте объявление о квартире в новостройке',
    intro:
      'Вставьте текст объявления. Мы сверим объект с реестром, найдём рискованные схемы оплаты и покажем, что спросить у продавца.',
    inputLabel: 'Вставьте текст объявления',
    placeholder: 'Например: ЖК …, корпус …, бронь за … тенге',
    check: 'Проверить',
    checking: 'Проверяем…',
    example: 'Пример',
    clear: 'Очистить',
    empty: 'Вставьте текст объявления или нажмите «Пример».',
    notInDemo:
      'Демо-режим: проверка произвольного текста появится после подключения бэкенда. Нажмите «Пример», чтобы увидеть, как выглядит результат.',
  },

  risk: {
    caption: 'Приоритет проверки',
    disclaimer: 'Зелёный результат не заменяет проверку конкретной сделки.',
    labels: {
      red: 'Высокий',
      yellow: 'Средний',
      green: 'Низкий',
      insufficient_data: 'Недостаточно данных',
      not_applicable: 'Неприменимо',
    } satisfies Record<Risk, string>,
    hints: {
      red: 'Источник подтверждает отсутствие основания, и продавец предлагает схему оплаты до ввода дома.',
      yellow: 'Есть признаки, которые стоит проверить до любых платежей.',
      green: 'Основание подтверждено, признаков риска в тексте не найдено.',
      insufficient_data: 'Не хватает сведений, чтобы однозначно определить объект или его статус.',
      not_applicable: 'Дом введён. Проверка долевого строительства неприменима.',
    } satisfies Record<Risk, string>,
  },

  result: {
    object: 'Объект',
    objectUnknown: 'Объект не определён',
    date: 'Дата объявления',
    confidence: 'Уверенность сопоставления (справочно)',
    codexTitle: 'Кодекс: 9 пунктов проверки',
    codexHint: 'Нажмите на пункт, чтобы увидеть доказательство.',
    evidenceMode: 'Доказательства',
    evidenceTitle: 'Текст объявления',
    evidenceHint: 'Подсвечены фрагменты, на которых основаны выводы.',
    noEvidence: 'Для этого пункта нет отдельного доказательства.',
    adviceTitle: 'Что это значит',
    questionsTitle: 'Что спросить у продавца',
    copy: 'Копировать',
    copied: 'Скопировано',
    missingTitle: 'Каких сведений не хватает',
    enAdviceNote: 'advice available in RU/KK only',
    notFoundNote: 'Объект с такими реквизитами не найден в реестре. Это не доказывает нарушение — нужно уточнить данные.',
    status: { ok: 'в порядке', fail: 'нарушен (подтверждено источником)', unknown: 'не удалось подтвердить', na: 'неприменимо' },
  },

  codex: {
    identified: 'Объект опознан',
    not_completed: 'Дом ещё не введён',
    basis: 'Есть основание привлечения денег (разрешение или гарантия)',
    no_preliminary: 'Нет предварительного договора',
    no_booking: 'Нет платной брони',
    no_direct: 'Нет оплаты напрямую застройщику',
    no_share: 'Нет паевых схем',
    developer_match: 'Застройщик совпадает',
    price_ok: 'Цена не ниже 75% медианы',
  } satisfies Record<CodexKey, string>,

  codexNotes: {
    completedNa: 'Дом введён. Проверка долевого строительства неприменима.',
    priceNotFull: 'Сумма в объявлении — не полная цена квартиры, расчёт не выполнялся.',
    priceNoMedian: 'Нет полной цены, площади или медианы — расчёт пропущен.',
    noRegistry: 'Объект не сопоставлен с реестром.',
    basisUnknown: 'Статус основания в реестре неизвестен (unknown).',
    textClean: 'В тексте объявления такая схема не предлагается.',
  },

  ev: {
    text: 'Цитата из объявления',
    registry: 'Запись реестра',
    lookup: 'Поиск в реестре',
    calculation: 'Расчёт цены',
    complex_id: 'complex_id',
    source_ref: 'Источник',
    date: 'Дата записи',
    field: 'Поле',
    value: 'Значение',
    keys: 'Ключи поиска',
    registryDate: 'Версия реестра',
    result: 'Результат',
    price: 'Полная цена',
    area: 'Площадь',
    perM2: 'Цена за м²',
    median: 'Медиана района',
    threshold: 'Порог 75%',
    district: 'Район',
    month: 'Месяц',
  },

  missing: {
    complex_name: 'Название ЖК',
    address: 'Точный адрес дома',
    building: 'Номер корпуса или очереди',
    basis_document: 'Документ-основание (разрешение или гарантия)',
    full_price: 'Полная цена квартиры',
  } satisfies Record<MissingKey, string>,

  flags: {
    no_permit: 'Нет основания',
    unknown_object: 'Нет в реестре',
    preliminary_contract: 'Предв. договор',
    early_booking: 'Платная бронь',
    direct_installment: 'Рассрочка застройщику',
    share_scheme: 'Паевая схема',
    developer_mismatch: 'Другой застройщик',
    price_anomaly: 'Низкая цена',
    completed: 'Дом введён',
  } satisfies Record<Flag, string>,

  specialist: {
    title: 'Объявления для проверки',
    intro: 'Сводка по объявлениям за день с основаниями предупреждений.',
    search: 'Поиск по ЖК, застройщику, тексту',
    groupByDev: 'Группировать по застройщику',
    sortByRisk: 'Сортировка по риску',
    sortHigh: 'сначала высокий',
    sortLow: 'сначала низкий',
    download: 'Скачать Excel',
    cols: { risk: 'Риск', complex: 'ЖК', developer: 'Застройщик', flags: 'Флаги', quote: 'Цитата', date: 'Дата' },
    noDeveloper: 'Застройщик не определён',
    notMatched: 'не сопоставлен',
    empty: 'Ничего не найдено.',
    rows: 'строк',
  },

  errors: {
    title: 'Где система ошибается',
    intro: 'Честный разбор качества. Все цифры на этой странице — демо-данные, а не результаты замеров.',
    metricsTitle: 'Метрики на валидации',
    compareTitle: 'Наша система и простой поиск по ключевым словам',
    ours: 'Наша система',
    baseline: 'Ключевые слова',
    examplesTitle: 'Примеры ошибок',
    expected: 'Ожидалось',
    got: 'Получено',
    metrics: {
      match_accuracy: 'Точность сопоставления',
      recall_red: 'Recall красного',
      macro_f1: 'Macro-F1 по 9 признакам',
      risk_f1: 'Взвешенный F1 риска',
      f1_kk: 'F1 для казахских текстов',
    },
    reasons: {
      translit: 'Транслит и казахское написание названия ЖК не сопоставлены с реестром.',
      paraphrase: 'Перефразированная бронь без ключевого слова «бронь» пропущена.',
      negation: 'Отрицание («тегін», «ақша алмаймыз») не распознано — ложный флаг.',
    },
  },

  about: {
    title: 'Как это работает',
    intro:
      'Adal Kodeks помогает покупателю и специалисту быстро понять, какие объявления о новостройках Актау стоит проверить в первую очередь. Цвет — это приоритет проверки, а не обвинение.',
    stepsTitle: 'Три шага',
    steps: [
      { title: 'Читаем объявление', text: 'Находим ЖК, корпус, адрес, цену и предлагаемые схемы оплаты — на русском и казахском.' },
      { title: 'Сверяем с реестром', text: 'Ищем запись именно по этому корпусу на дату объявления и сравниваем цену с медианой района.' },
      { title: 'Объясняем', text: 'Показываем уровень приоритета, доказательства и вопросы, которые стоит задать продавцу.' },
    ],
    principlesTitle: 'Принципы Кодекса',
    principles: [
      { title: 'Решает код, а не ИИ', text: 'Уровень риска выставляют прозрачные правила. ИИ только помогает прочитать текст.' },
      { title: '✗ только при подтверждении источника', text: 'Нарушение отмечается, только если его прямо подтверждает компетентный источник или сам текст объявления.' },
      { title: 'Нет данных = «?»', text: 'Если сведений не хватает, мы честно пишем «не удалось подтвердить» и подсказываем, что уточнить.' },
      { title: 'Каждый вывод с доказательством', text: 'Цитата из объявления, датированная запись реестра или расчёт цены.' },
    ],
    legal: 'Нормативная основа: Закон РК от 07.04.2016 № 486-V «О долевом участии в жилищном строительстве».',
  },
}

export type Dict = typeof ru

const kk: Dict = {
  appName: 'Adal Kodeks',
  tagline: 'Ақтаудағы жаңа үйлер туралы хабарландыруларды тексеру',
  nav: { check: 'Тексеру', specialist: 'Маман', errors: 'Қателер', about: 'Қалай жұмыс істейді' },
  langSwitch: 'Интерфейс тілі',
  demoBadge: 'демо-деректер',

  home: {
    title: 'Жаңа үйдегі пәтер туралы хабарландыруды тексеріңіз',
    intro:
      'Хабарландыру мәтінін қойыңыз. Біз нысанды тізіліммен салыстырып, тәуекелді төлем схемаларын табамыз және сатушыдан не сұрау керегін көрсетеміз.',
    inputLabel: 'Хабарландыру мәтінін қойыңыз',
    placeholder: 'Мысалы: … ТК, … корпус, … теңгеге бронь',
    check: 'Тексеру',
    checking: 'Тексеріп жатырмыз…',
    example: 'Мысал',
    clear: 'Тазалау',
    empty: 'Хабарландыру мәтінін қойыңыз немесе «Мысал» батырмасын басыңыз.',
    notInDemo:
      'Демо-режим: еркін мәтінді тексеру бэкенд қосылғаннан кейін пайда болады. Нәтиже қалай көрінетінін көру үшін «Мысал» батырмасын басыңыз.',
  },

  risk: {
    caption: 'Тексеру басымдығы',
    disclaimer: 'Жасыл нәтиже нақты мәмілені тексеруді алмастырмайды.',
    labels: {
      red: 'Жоғары',
      yellow: 'Орташа',
      green: 'Төмен',
      insufficient_data: 'Деректер жеткіліксіз',
      not_applicable: 'Қолданылмайды',
    },
    hints: {
      red: 'Дереккөз негіздің жоқтығын растайды, ал сатушы үй пайдалануға берілгенге дейін төлем схемасын ұсынады.',
      yellow: 'Кез келген төлемге дейін тексеру керек белгілер бар.',
      green: 'Негіз расталған, мәтінде тәуекел белгілері табылмады.',
      insufficient_data: 'Нысанды немесе оның мәртебесін біржақты анықтауға мәлімет жетпейді.',
      not_applicable: 'Үй пайдалануға берілген. Үлестік құрылысты тексеру қолданылмайды.',
    },
  },

  result: {
    object: 'Нысан',
    objectUnknown: 'Нысан анықталмады',
    date: 'Хабарландыру күні',
    confidence: 'Салыстыру сенімділігі (анықтама үшін)',
    codexTitle: 'Кодекс: тексерудің 9 тармағы',
    codexHint: 'Дәлелді көру үшін тармақты басыңыз.',
    evidenceMode: 'Дәлелдер',
    evidenceTitle: 'Хабарландыру мәтіні',
    evidenceHint: 'Қорытындылар негізделген үзінділер белгіленген.',
    noEvidence: 'Бұл тармақ үшін бөлек дәлел жоқ.',
    adviceTitle: 'Бұл нені білдіреді',
    questionsTitle: 'Сатушыдан не сұрау керек',
    copy: 'Көшіру',
    copied: 'Көшірілді',
    missingTitle: 'Қандай мәліметтер жетіспейді',
    enAdviceNote: 'advice available in RU/KK only',
    notFoundNote: 'Мұндай деректемелері бар нысан тізілімнен табылмады. Бұл бұзушылықты дәлелдемейді — деректерді нақтылау керек.',
    status: { ok: 'тәртіпте', fail: 'бұзылған (дереккөз растаған)', unknown: 'растау мүмкін болмады', na: 'қолданылмайды' },
  },

  codex: {
    identified: 'Нысан анықталды',
    not_completed: 'Үй әлі пайдалануға берілмеген',
    basis: 'Ақша тартуға негіз бар (рұқсат немесе кепілдік)',
    no_preliminary: 'Алдын ала шарт жоқ',
    no_booking: 'Ақылы бронь жоқ',
    no_direct: 'Құрылыс салушыға тікелей төлем жоқ',
    no_share: 'Пайлық схемалар жоқ',
    developer_match: 'Құрылыс салушы сәйкес келеді',
    price_ok: 'Баға медиананың 75%-ынан төмен емес',
  },

  codexNotes: {
    completedNa: 'Үй пайдалануға берілген. Үлестік құрылысты тексеру қолданылмайды.',
    priceNotFull: 'Хабарландырудағы сома — пәтердің толық бағасы емес, есептеу жүргізілмеді.',
    priceNoMedian: 'Толық баға, аудан немесе медиана жоқ — есептеу өткізіліп жіберілді.',
    noRegistry: 'Нысан тізіліммен салыстырылмады.',
    basisUnknown: 'Тізілімде негіздің мәртебесі белгісіз (unknown).',
    textClean: 'Хабарландыру мәтінінде мұндай схема ұсынылмайды.',
  },

  ev: {
    text: 'Хабарландырудан дәйексөз',
    registry: 'Тізілім жазбасы',
    lookup: 'Тізілімнен іздеу',
    calculation: 'Баға есебі',
    complex_id: 'complex_id',
    source_ref: 'Дереккөз',
    date: 'Жазба күні',
    field: 'Өріс',
    value: 'Мәні',
    keys: 'Іздеу кілттері',
    registryDate: 'Тізілім нұсқасы',
    result: 'Нәтиже',
    price: 'Толық баға',
    area: 'Ауданы',
    perM2: '1 м² бағасы',
    median: 'Аудан медианасы',
    threshold: '75% шегі',
    district: 'Аудан',
    month: 'Ай',
  },

  missing: {
    complex_name: 'ТК атауы',
    address: 'Үйдің нақты мекенжайы',
    building: 'Корпус немесе кезек нөмірі',
    basis_document: 'Негіз құжаты (рұқсат немесе кепілдік)',
    full_price: 'Пәтердің толық бағасы',
  },

  flags: {
    no_permit: 'Негіз жоқ',
    unknown_object: 'Тізілімде жоқ',
    preliminary_contract: 'Алдын ала шарт',
    early_booking: 'Ақылы бронь',
    direct_installment: 'Салушыға бөліп төлеу',
    share_scheme: 'Пайлық схема',
    developer_mismatch: 'Басқа салушы',
    price_anomaly: 'Төмен баға',
    completed: 'Үй берілген',
  },

  specialist: {
    title: 'Тексеруге арналған хабарландырулар',
    intro: 'Ескерту негіздерімен бірге күндізгі хабарландырулар жиынтығы.',
    search: 'ТК, құрылыс салушы, мәтін бойынша іздеу',
    groupByDev: 'Құрылыс салушы бойынша топтау',
    sortByRisk: 'Тәуекел бойынша сұрыптау',
    sortHigh: 'алдымен жоғары',
    sortLow: 'алдымен төмен',
    download: 'Excel жүктеу',
    cols: { risk: 'Тәуекел', complex: 'ТК', developer: 'Құрылыс салушы', flags: 'Белгілер', quote: 'Дәйексөз', date: 'Күні' },
    noDeveloper: 'Құрылыс салушы анықталмады',
    notMatched: 'салыстырылмады',
    empty: 'Ештеңе табылмады.',
    rows: 'жол',
  },

  errors: {
    title: 'Жүйе қай жерде қателеседі',
    intro: 'Сапаны адал талдау. Бұл беттегі барлық сандар — өлшеу нәтижелері емес, демо-деректер.',
    metricsTitle: 'Валидациядағы метрикалар',
    compareTitle: 'Біздің жүйе және кілт сөздер бойынша қарапайым іздеу',
    ours: 'Біздің жүйе',
    baseline: 'Кілт сөздер',
    examplesTitle: 'Қате мысалдары',
    expected: 'Күтілген',
    got: 'Алынған',
    metrics: {
      match_accuracy: 'Салыстыру дәлдігі',
      recall_red: 'Қызыл recall',
      macro_f1: '9 белгі бойынша macro-F1',
      risk_f1: 'Тәуекелдің салмақталған F1',
      f1_kk: 'Қазақша мәтіндер үшін F1',
    },
    reasons: {
      translit: 'ТК атауының транслиті мен қазақша жазылуы тізіліммен салыстырылмады.',
      paraphrase: '«Бронь» сөзі жоқ, басқаша айтылған бронь өткізіліп жіберілді.',
      negation: 'Терістеу («тегін», «ақша алмаймыз») танылмады — жалған белгі.',
    },
  },

  about: {
    title: 'Қалай жұмыс істейді',
    intro:
      'Adal Kodeks сатып алушы мен маманға Ақтаудағы жаңа үйлер туралы қай хабарландыруларды бірінші кезекте тексеру керегін тез түсінуге көмектеседі. Түс — айыптау емес, тексеру басымдығы.',
    stepsTitle: 'Үш қадам',
    steps: [
      { title: 'Хабарландыруды оқимыз', text: 'ТК, корпус, мекенжай, баға және ұсынылған төлем схемаларын табамыз — орысша және қазақша.' },
      { title: 'Тізіліммен салыстырамыз', text: 'Хабарландыру күніне дәл осы корпус бойынша жазбаны іздеп, бағаны аудан медианасымен салыстырамыз.' },
      { title: 'Түсіндіреміз', text: 'Басымдық деңгейін, дәлелдерді және сатушыға қоятын сұрақтарды көрсетеміз.' },
    ],
    principlesTitle: 'Кодекс қағидалары',
    principles: [
      { title: 'Шешімді ЖИ емес, код қабылдайды', text: 'Тәуекел деңгейін ашық ережелер қояды. ЖИ тек мәтінді оқуға көмектеседі.' },
      { title: '✗ тек дереккөз растағанда', text: 'Бұзушылық құзыретті дереккөз немесе хабарландыру мәтінінің өзі тікелей растағанда ғана белгіленеді.' },
      { title: 'Дерек жоқ = «?»', text: 'Мәлімет жетпесе, «растау мүмкін болмады» деп адал жазамыз және нені нақтылау керегін айтамыз.' },
      { title: 'Әр қорытынды дәлелмен', text: 'Хабарландырудан дәйексөз, күні көрсетілген тізілім жазбасы немесе баға есебі.' },
    ],
    legal: 'Нормативтік негіз: ҚР 2016 жылғы 07.04. № 486-V «Тұрғын үй құрылысына үлестік қатысу туралы» Заңы.',
  },
}

const en: Dict = {
  appName: 'Adal Kodeks',
  tagline: 'Checking new-build apartment listings in Aktau',
  nav: { check: 'Check', specialist: 'Specialist', errors: 'Errors', about: 'How it works' },
  langSwitch: 'Interface language',
  demoBadge: 'demo data',

  home: {
    title: 'Check a new-build apartment listing',
    intro:
      'Paste the listing text. We match the property against the registry, detect risky payment schemes and show what to ask the seller.',
    inputLabel: 'Paste the listing text',
    placeholder: 'E.g.: Residential complex …, building …, booking fee … tenge',
    check: 'Check',
    checking: 'Checking…',
    example: 'Example',
    clear: 'Clear',
    empty: 'Paste a listing or press “Example”.',
    notInDemo:
      'Demo mode: checking arbitrary text will be available once the backend is connected. Press “Example” to see what a result looks like.',
  },

  risk: {
    caption: 'Review priority',
    disclaimer: 'A green result does not replace checking the specific deal.',
    labels: {
      red: 'High',
      yellow: 'Medium',
      green: 'Low',
      insufficient_data: 'Insufficient data',
      not_applicable: 'Not applicable',
    },
    hints: {
      red: 'A source confirms there is no legal basis, and the seller offers a pre-completion payment scheme.',
      yellow: 'There are signs worth checking before making any payment.',
      green: 'Legal basis confirmed, no risk signs found in the text.',
      insufficient_data: 'Not enough information to identify the property or its status unambiguously.',
      not_applicable: 'The building is completed. Shared-construction checks do not apply.',
    },
  },

  result: {
    object: 'Property',
    objectUnknown: 'Property not identified',
    date: 'Listing date',
    confidence: 'Match confidence (for reference)',
    codexTitle: 'Codex: 9 checkpoints',
    codexHint: 'Tap an item to see the evidence.',
    evidenceMode: 'Evidence',
    evidenceTitle: 'Listing text',
    evidenceHint: 'Highlighted fragments support the conclusions.',
    noEvidence: 'No separate evidence for this item.',
    adviceTitle: 'What it means',
    questionsTitle: 'What to ask the seller',
    copy: 'Copy',
    copied: 'Copied',
    missingTitle: 'Missing information',
    enAdviceNote: 'advice available in RU/KK only',
    notFoundNote: 'No property with these details was found in the registry. This does not prove a violation — the details need clarifying.',
    status: { ok: 'OK', fail: 'violated (confirmed by source)', unknown: 'could not confirm', na: 'not applicable' },
  },

  codex: {
    identified: 'Property identified',
    not_completed: 'Building not yet completed',
    basis: 'Legal basis to raise funds (permit or guarantee)',
    no_preliminary: 'No preliminary contract',
    no_booking: 'No paid booking',
    no_direct: 'No direct payment to developer',
    no_share: 'No share/co-op schemes',
    developer_match: 'Developer matches',
    price_ok: 'Price not below 75% of median',
  },

  codexNotes: {
    completedNa: 'The building is completed. Shared-construction checks do not apply.',
    priceNotFull: 'The amount in the listing is not the full price, so no calculation was made.',
    priceNoMedian: 'No full price, area or median — calculation skipped.',
    noRegistry: 'The property was not matched to the registry.',
    basisUnknown: 'Basis status in the registry is unknown.',
    textClean: 'The listing text does not offer this scheme.',
  },

  ev: {
    text: 'Quote from the listing',
    registry: 'Registry record',
    lookup: 'Registry lookup',
    calculation: 'Price calculation',
    complex_id: 'complex_id',
    source_ref: 'Source',
    date: 'Record date',
    field: 'Field',
    value: 'Value',
    keys: 'Search keys',
    registryDate: 'Registry version',
    result: 'Result',
    price: 'Full price',
    area: 'Area',
    perM2: 'Price per m²',
    median: 'District median',
    threshold: '75% threshold',
    district: 'District',
    month: 'Month',
  },

  missing: {
    complex_name: 'Residential complex name',
    address: 'Exact building address',
    building: 'Building or phase number',
    basis_document: 'Basis document (permit or guarantee)',
    full_price: 'Full apartment price',
  },

  flags: {
    no_permit: 'No basis',
    unknown_object: 'Not in registry',
    preliminary_contract: 'Preliminary contract',
    early_booking: 'Paid booking',
    direct_installment: 'Developer installments',
    share_scheme: 'Share scheme',
    developer_mismatch: 'Other developer',
    price_anomaly: 'Low price',
    completed: 'Completed',
  },

  specialist: {
    title: 'Listings to review',
    intro: 'Daily summary of listings with the grounds for each warning.',
    search: 'Search by complex, developer, text',
    groupByDev: 'Group by developer',
    sortByRisk: 'Sort by risk',
    sortHigh: 'highest first',
    sortLow: 'lowest first',
    download: 'Download Excel',
    cols: { risk: 'Risk', complex: 'Complex', developer: 'Developer', flags: 'Flags', quote: 'Quote', date: 'Date' },
    noDeveloper: 'Developer not identified',
    notMatched: 'not matched',
    empty: 'Nothing found.',
    rows: 'rows',
  },

  errors: {
    title: 'Where the system fails',
    intro: 'An honest look at quality. All numbers on this page are demo data, not measured results.',
    metricsTitle: 'Validation metrics',
    compareTitle: 'Our system vs simple keyword search',
    ours: 'Our system',
    baseline: 'Keywords',
    examplesTitle: 'Error examples',
    expected: 'Expected',
    got: 'Got',
    metrics: {
      match_accuracy: 'Match accuracy',
      recall_red: 'Red recall',
      macro_f1: 'Macro-F1 over 9 flags',
      risk_f1: 'Weighted risk F1',
      f1_kk: 'F1 on Kazakh texts',
    },
    reasons: {
      translit: 'Transliterated / Kazakh spelling of the complex name was not matched to the registry.',
      paraphrase: 'A paraphrased booking without the word “booking” was missed.',
      negation: 'Negation (“free”, “we take no money”) was not recognised — false flag.',
    },
  },

  about: {
    title: 'How it works',
    intro:
      'Adal Kodeks helps buyers and specialists see which new-build listings in Aktau should be checked first. The colour is a review priority, not an accusation.',
    stepsTitle: 'Three steps',
    steps: [
      { title: 'Read the listing', text: 'Find the complex, building, address, price and payment schemes — in Russian and Kazakh.' },
      { title: 'Check the registry', text: 'Look up the record for this exact building on the listing date and compare the price with the district median.' },
      { title: 'Explain', text: 'Show the priority level, the evidence and questions to ask the seller.' },
    ],
    principlesTitle: 'Codex principles',
    principles: [
      { title: 'Code decides, not AI', text: 'Risk levels are set by transparent rules. AI only helps read the text.' },
      { title: '✗ only with source confirmation', text: 'A violation is marked only when a competent source or the listing text itself directly confirms it.' },
      { title: 'No data = “?”', text: 'If information is missing, we say “could not confirm” and suggest what to clarify.' },
      { title: 'Every conclusion has evidence', text: 'A quote from the listing, a dated registry record or a price calculation.' },
    ],
    legal: 'Legal basis: Law of the Republic of Kazakhstan No. 486-V of 07.04.2016 “On shared participation in housing construction”.',
  },
}

export const dictionaries: Record<Lang, Dict> = { ru, kk, en }
