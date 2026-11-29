# SUBMISSION — Adal Kodeks

AI Hackathon 2026, трек **Adal Baspana**: предварительная проверка объявлений о продаже квартир в новостройках Актау.

- **Репозиторий:** https://github.com/tursyer2011-boop/Adal-Kodeks
- **Финальный коммит:** [`b938c8c`](https://github.com/tursyer2011-boop/Adal-Kodeks/commit/b938c8c02411f314514d0ae41f97833030549ee7) — последний коммит с кодом и данными; этот файл обновлён следующим коммитом только ради ссылки

## Состав сдачи (ТЗ, раздел 10)

| Артефакт | Где | Статус |
|---|---|---|
| Код, Makefile, README | корень репозитория | готово |
| `make predict` в Docker | `backend/Dockerfile`, `Makefile` | готово; на машине команды Docker не установлен, шаги образа проверены в чистом venv на Python 3.12 |
| `data/registry.csv` с источниками | `data/` | 18 записей: 5 из gov.kz (прокуратура), 13 со статусом unknown — первоисточник не найден |
| `data/market_prices.csv` | `data/` | структура и скрипт расчёта готовы; данных нет, так как нет реальных объявлений (учебные медианы — `market_prices_synthetic.csv`) |
| Размеченные объявления train / val | `data/listings_*.jsonl`, `data/labels_*.jsonl` | 103 / 53, все синтетические; реальные объявления не собраны |
| JSON-схемы входа и выхода | `data/schemas/` | готово |
| `predictions_val.jsonl` | `data/predictions_val.jsonl` | готово (`adal check` на val, только правила) |
| Интерфейс покупателя (RU/KK) | `frontend/` (веб, ещё и EN) | готово |
| Таблица специалиста с сортировкой, цитатами и Excel | `frontend/` → `/specialist`, API `GET /specialist` | готово |
| Метрики на валидации | `data/metrics.json`, README | готово (синтетика; реальных нет) |
| Демо-видео и презентация | — | не готово |

## Как проверить

```bash
make setup
make predict          # или: make predict-local
make test
```

Подробно — в README.md.
