# SUBMISSION — Adal Kodeks

AI Hackathon 2026, трек **Adal Baspana**: предварительная проверка объявлений о продаже квартир в новостройках Актау.

- **Репозиторий:** https://github.com/tursyer2011-boop/Adal-Kodeks
- **Финальный коммит:** тег [`submission`](https://github.com/tursyer2011-boop/Adal-Kodeks/tree/submission) указывает на последний коммит ветки `main`
  ([история до него](https://github.com/tursyer2011-boop/Adal-Kodeks/commits/submission)). Коммит не может содержать свой собственный хэш,
  поэтому ссылка дана через тег; хэш финального коммита также указан при сдаче на платформе.

## Состав сдачи (ТЗ, раздел 10)

| Артефакт | Где | Статус |
|---|---|---|
| Код, Makefile, README | корень репозитория | готово |
| `make predict` в Docker | `backend/Dockerfile`, `Makefile`, команды `docker build` / `docker run` в README | готово, проверено в Docker 29.9.3 (повторно 30.11.2026, `docker build --load`) |
| `data/registry.csv` с источниками | `data/` | 18 записей: 5 из gov.kz (прокуратура), 13 со статусом unknown — первоисточник не найден |
| `data/market_prices.csv` | `data/` | структура и скрипт расчёта готовы; данных нет: в реальных объявлениях цена только в карточке (учебные медианы — `market_prices_synthetic.csv`) |
| Размеченные объявления train / val | `data/listings_*.jsonl`, `data/labels_*.jsonl` | 103 / 53, синтетические |
| Реальные объявления | `data/listings_real.jsonl` | 10 (Krisha.kz, OLX), только оценка; эталонной разметки нет, ручная оценка в README |
| JSON-схемы входа и выхода | `data/schemas/` | готово |
| `predictions_val.jsonl` | `data/predictions_val.jsonl` | готово (`adal check` на val в Docker, только правила) |
| Интерфейс покупателя (RU/KK) | `frontend/` (веб, ещё и EN) | готово: книга Кодекса из 9 пунктов с доказательствами, чат Adal AI, заявления продавца, демо-проверка документа, обучающий гид |
| Таблица специалиста с сортировкой, цитатами и Excel | `frontend/` → `/specialist`, API `GET /specialist`, `GET /specialist/export.xlsx` | готово |
| Метрики на валидации | `data/metrics.json`, README | синтетика — метрики против базового варианта; 10 реальных — ручная оценка (6 верно, 3 ошибки, 1 спорно) |
| Чат с застройщиком (демо) | `frontend/` → `/chat` | готово: отвечает программа по записи реестра, не живой застройщик |
| Автообновление реестра и СМИ | `backend/adal/refresh.py`, `data/sources.csv` | готово: 2 ленты и прокуратура доступны, 3 источника — «нет доступа» (причины в README); журнал, предложения, откат |
| «ЖК не найден», заявки, каталог ЖК | `frontend/` → результат, `/specialist`, `/catalog`; API `/requests`, `/catalog` | готово: заявка без персональных данных, добавление специалистом со статусами unknown, ссылки застройщиков только из `data/developer_links.csv` (сейчас пусто — «нет данных») |
| Тесты | `backend/tests/` | 80 тестов pytest проходят |
| Демо-видео и презентация | — | не готово |

## AI-инструменты и провайдер

- **LLM-провайдер:** AlemLLM (платформа plus.alem.ai, API `https://llm.alem.ai/v1`), модель `alemllm` — единственная, доступная с нашим ключом.
  Используется для поиска перефразированных схем оплаты, в чате Adal AI и (только по галочке) в демо-проверке документа. Статусы Кодекса считает код.
- **Условия обработки данных alem.ai не подтверждены.** В LLM отправлялись только синтетические объявления и публичные объявления без телефонов и имён.
- **Claude Code (Anthropic)** — AI-ассистент при разработке: код, генератор синтетических данных, документация.

## Как проверить

```bash
docker build --load -t adal-kodeks backend
docker run --rm -v "$PWD/data:/data:ro" -v "$PWD/output:/out" adal-kodeks check \
  --listings /data/listings_val.jsonl \
  --registry /data/registry.csv /data/registry_synthetic.csv \
  --prices /data/market_prices.csv /data/market_prices_synthetic.csv \
  --out /out/predictions_val.jsonl
```

Или через make: `make setup && make predict && make test`. Подробно — в README.md.
