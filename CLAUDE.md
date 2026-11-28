# Adal Kodeks

Проект для AI Hackathon 2026, трек **Adal Baspana**.
Суть: предварительная проверка объявлений о продаже квартир в новостройках **Актау** —
сопоставление с реестром корпусов, извлечение признаков из текста (RU/KK), уровень
приоритета проверки и доказательства (evidence) для каждого вывода.

## Структура

```
frontend/          веб-интерфейс (Vite + React + TS + Tailwind + react-router + xlsx)
  src/api.ts       ЕДИНСТВЕННЫЙ слой доступа к данным: fetch к backend/api (VITE_API_URL),
                   при недоступности API — демо-данные из src/mock (source = 'mock')
  src/mock/data.ts демо-данные на случай недоступного API (формат выхода по ТЗ 5.2)
  src/i18n.ts      все тексты интерфейса RU / KK / EN
  src/types.ts     типы входа/выхода по ТЗ
  src/codex.ts     отображение результата в 9 пунктов «Кодекса» (только представление)
  src/pages/       Home (/), Specialist (/specialist), Errors (/errors), About (/about)
backend/           Python 3.12, .venv
  adal/            ядро правил: normalize, matcher, registry, extract, price, risk, advice, pipeline,
                   lexicon/ (словари RU/KK), cli.py (`adal check`, `adal validate`), eval.py (метрики)
  api/             FastAPI: /check, /batch, /specialist, /registry, /metrics (main.py, codex.py)
  tests/           pytest (правила + API)
  requirements.txt
  pyproject.toml
  Dockerfile       образ python:3.12-slim для `make predict`
data/              входные данные (только файлы, без БД)
  schemas/         JSON-схемы входа/выхода
docs/              ТЗ (TZ_Adal_Baspana.pdf) и документация
Makefile
.env.example       шаблон ключей LLM (реальный .env не коммитится)
```

## Как запускать

| Команда | Что делает |
|---|---|
| `make setup` | создаёт `backend/.venv`, ставит зависимости бэка и `npm install` во frontend/ |
| `make test` | pytest в backend/ |
| `make predict` | собирает Docker-образ и запускает `adal check` на `data/` |
| `make dev-backend` | API: `py -3.12 -m uvicorn api.main:app --port 8000` из backend/ |
| `make predict-local` | `adal check` + `adal validate` на val без Docker |
| `make validate` | проверка данных в data/ |
| `make dev-frontend` | dev-сервер фронта (`npm run dev`, http://localhost:5173) |

Фронт без make:

```bash
cd frontend
npm install
npm run dev      # разработка, http://localhost:5173
npm run build    # проверка типов + production-сборка в frontend/dist
```

CLI напрямую: `adal check --listings listings_val.jsonl --registry registry.csv --prices market_prices.csv --out predictions_val.jsonl`.

## Правила работы

- Коммитить после каждого завершённого этапа с понятным сообщением.
- Перед крупными изменениями показывать план и ждать согласия.
- Ничего не придумывать: если данных/требований нет — спросить или пометить TODO.
- Данные реестра — только из источников с указанием даты получения (source_ref = ссылка + дата обращения).
- Память LLM **не является источником** данных (ни для реестра, ни для цен, ни для статусов).
- Никаких Postgres и внешних сервисов: данные только файлами в `data/`.
- Секреты только в `.env` (он в `.gitignore`).
- Python только через `py -3.12` / `backend/.venv`. Метрики: `py -3.12 -m adal.eval` → `data/metrics.json`.
- Не использовать слово «мошенник»: только «приоритет проверки».
- Фронт: все обращения к данным — только через `src/api.ts`; все строки — только в `src/i18n.ts`.
  Моковые ЖК/застройщики вымышлены и помечены «демо», реальные названия в моки не вносить.

## Краткое резюме ТЗ (полный текст: docs/TZ_Adal_Baspana.pdf)

### 9 флагов (раздел 4.1)

| Флаг | Когда ставится |
|---|---|
| `no_permit` | корпус однозначно сопоставлен, в источнике на дату объявления подтверждено отсутствие обоих оснований (`confirmed_absent`) |
| `unknown_object` | данных для поиска достаточно, но объекта нет в реестре (`not_found`); неполный адрес → `insufficient_data` без флага |
| `preliminary_contract` | продажа по предварительному ДКП до ввода дома |
| `early_booking` | продавец просит плату/задаток за закрепление квартиры (бесплатная запись и отказ брать деньги — не флаг) |
| `direct_installment` | оплата или рассрочка напрямую застройщику до ввода |
| `share_scheme` | паевые взносы, ЖСК, «инвестиционный договор», «долевое участие через ТОО» |
| `developer_mismatch` | в тексте прямо назван застройщик, отличный от застройщика подтверждённого корпуса |
| `price_anomaly` | полная цена за м² **строго ниже** 75% медианы микрорайона (медиана за 12 полных месяцев до месяца объявления) |
| `completed` | ввод корпуса к дате объявления подтверждён реестром |

Признак ставится, только если продавец **сам предлагает** схему. Отрицания, цитаты чужих слов,
предупреждения и просто упоминание ключевого слова — не флаг.

### Уровни риска и порядок применения (раздел 4.2)

1. Определить `match_status` и стадию строительства.
2. Если ввод подтверждён → `construction_scope = completed`, сообщение «Дом введён. Проверка долевого
   строительства неприменима»; при `developer_mismatch` или `price_anomaly` → **yellow**, иначе **not_applicable**.
3. Для остальных — сверху вниз: **red** → **yellow** → **insufficient_data** → **green**.
   - red: подтверждены строительство, `no_permit` и хотя бы одна из 4 схем оплаты.
   - yellow: `developer_mismatch`, `price_anomaly`, статус `problem` или `no_permit`; либо схема оплаты при подтверждённом строящемся корпусе.
   - insufficient_data: не определены идентификация, стадия или основание, и нет независимого повода для yellow.
   - green: корпус строится, `permit` или `guarantee` подтверждены, иных признаков нет.

Неполное объявление или несколько кандидатов → `match_status = insufficient_data`; достаточные реквизиты
без совпадения → `not_found`; в обоих случаях `complex_id = null` и запрос уточнения.
Цвет — приоритет проверки, не обвинение. «Зелёный результат не заменяет проверку конкретной сделки».

### Жёсткие правила

- `confirmed_absent` — **только** при прямом подтверждении компетентного источника (управление строительства,
  прокуратура, Единый оператор, акимат). Отсутствие в найденных списках, пропуск реквизитов, упоминание банка → `unknown`.
- Каждая цитата в `evidence.quote` — **точная подстрока** текста объявления (своя проверка validate в репозитории).
- Evidence: схемы оплаты → `text`; `no_permit`/`completed`/`developer_mismatch` → `registry`
  (complex_id, source_ref, field, value; для mismatch ещё и цитата); `unknown_object` → `lookup`;
  `price_anomaly` → `calculation` (цена, площадь, медиана, район, месяц).
- `price_kind`: full | deposit | monthly | unknown; в расчёте цены участвует только `full`.
- Вывод LLM без доказательства считается ошибкой.
