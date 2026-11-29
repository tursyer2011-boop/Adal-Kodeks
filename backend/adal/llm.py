"""LLM-слой: поиск перефразированных схем оплаты, которые не нашли правила.

OpenAI-совместимый API (alem.ai). Настройки — переменные окружения или backend/.env:
    LLM_BASE_URL, LLM_API_KEY, LLM_MODEL, LLM_TIMEOUT (с, по умолчанию 20),
    LLM_RPM (запросов в минуту, по умолчанию 12: у провайдера лимит 15/мин), LLM_RETRIES (повторов после 429, по умолчанию 3),
    LLM_PRICE_INPUT_PER_1M, LLM_PRICE_OUTPUT_PER_1M, LLM_PRICE_CURRENCY (для расчёта стоимости; если не заданы — не считается).
Роутер моделей: LLM_MODEL_CHAT (ru/en, по умолчанию LLM_MODEL), LLM_MODEL_KK (казахские сообщения, запасной — LLM_MODEL_CHAT),
LLM_MODEL_VERIFY (независимый проверяющий; пусто — проверяющего нет). Один ограничитель частоты на все модели.
Без LLM_API_KEY слой выключен.

Гарантии:
- LLM вызывается, только если правила не нашли ни одной схемы оплаты;
- принимаются только флаги из 4 схем и только с цитатой — ТОЧНОЙ подстрокой текста;
- цитата отбрасывается, если в ней отрицание или если её предложение — предупреждение (те же словари, что у правил);
- невалидный JSON, таймаут или ошибка API -> пустой результат, проверка продолжается;
- LLM не выставляет risk: уровень считается правилами по итоговому набору флагов.
Значения ключа никогда не выводятся.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from . import lexicon as L
from .extract import SCHEME_FLAGS, TextFlag, clauses, sentences

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"

SYSTEM_PROMPT = """Ты помогаешь проверять объявления о продаже квартир в новостройках Актау (Казахстан). Текст может быть на русском, казахском или смешанном языке.
Найди, предлагает ли ПРОДАВЕЦ САМ одну из схем оплаты до ввода дома:
- preliminary_contract — продажа по предварительному договору купли-продажи (в т.ч. «соглашение о намерениях», «алдын ала шарт»), основной договор позже;
- early_booking — просьба внести плату, задаток, предоплату или любую сумму, чтобы закрепить/удержать квартиру за покупателем;
- direct_installment — оплата или рассрочка напрямую застройщику/продавцу, без банка;
- share_scheme — паевые взносы, ЖСК, «инвестиционный договор», соинвестирование, «долевое участие через ТОО».
НЕ считаются признаком: отрицания («не берём бронь», «алмаймыз»), цитаты чужих слов, предупреждения и информационные сообщения о запрещённых схемах, бесплатная запись на просмотр, договор о долевом участии (ДДУ / үлестік қатысу шарты), ипотека и рассрочка через банк, простое упоминание слова без предложения.
Ответь ТОЛЬКО JSON без пояснений: {"flags": [{"flag": "<код>", "quote": "<фрагмент>"}]}.
quote — короткий фрагмент, скопированный из текста СИМВОЛ В СИМВОЛ (без изменений, без перевода), в котором продавец предлагает схему. Если схем нет: {"flags": []}."""


def _read_env_file(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


@dataclass
class Settings:
    base_url: str = ""
    api_key: str = field(default="", repr=False)
    model: str = ""
    timeout: float = 20.0
    rpm: float = 12.0
    retries: int = 3
    price_in: float | None = None
    price_out: float | None = None
    currency: str = ""
    model_chat: str = ""
    model_kk: str = ""
    model_verify: str = ""

    @property
    def enabled(self) -> bool:
        return bool(self.api_key and self.base_url and self.model)

    @classmethod
    def load(cls, env_file: Path = ENV_FILE) -> "Settings":
        f = _read_env_file(env_file)
        get = lambda k, d="": os.environ.get(k) or f.get(k) or d  # noqa: E731

        def num(k: str) -> float | None:
            try:
                return float(get(k)) if get(k) else None
            except ValueError:
                return None

        return cls(base_url=get("LLM_BASE_URL"), api_key=get("LLM_API_KEY"), model=get("LLM_MODEL"),
                   timeout=num("LLM_TIMEOUT") or 20.0, rpm=num("LLM_RPM") or 12.0,
                   retries=int(num("LLM_RETRIES") if num("LLM_RETRIES") is not None else 3), price_in=num("LLM_PRICE_INPUT_PER_1M"),
                   price_out=num("LLM_PRICE_OUTPUT_PER_1M"), currency=get("LLM_PRICE_CURRENCY"),
                   model_chat=get("LLM_MODEL_CHAT") or get("LLM_MODEL"), model_kk=get("LLM_MODEL_KK"),
                   model_verify=get("LLM_MODEL_VERIFY"))


class LLMError(RuntimeError):
    """Понятная ошибка ИИ-слоя (без значений ключа)."""


@dataclass
class Stats:
    calls: int = 0
    errors: int = 0
    rejected: int = 0
    accepted: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    seconds: float = 0.0
    rate_limited: int = 0
    waited_s: float = 0.0


_JSON = re.compile(r"\{.*\}", re.S)


def parse_response(content: str, text: str) -> tuple[list[TextFlag], int]:
    """Разбор ответа модели. Возвращает (принятые флаги, число отброшенных элементов)."""
    m = _JSON.search(content or "")
    if not m:
        return [], 1
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        return [], 1
    items = data.get("flags") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return [], 1
    accepted: dict[str, TextFlag] = {}
    rejected = 0
    for it in items:
        if not isinstance(it, dict):
            rejected += 1
            continue
        flag, quote = it.get("flag"), it.get("quote")
        if flag not in SCHEME_FLAGS or not isinstance(quote, str):
            rejected += 1
            continue
        quote = quote.strip().strip("«»\"'")
        if len(quote) < 3 or quote not in text or not _allowed(text, quote, flag):
            rejected += 1
            continue
        accepted.setdefault(flag, TextFlag(flag, quote))
    return [accepted[f] for f in SCHEME_FLAGS if f in accepted], rejected


def _allowed(text: str, quote: str, flag: str) -> bool:
    """Те же запреты, что у правил: отрицание в цитате, предупреждение или чужие слова в предложении."""
    start = text.find(quote)
    q_low = quote.lower()
    if L.NEGATION.search(q_low):
        return False
    if flag == "early_booking" and L.BOOKING_FREE.search(q_low):
        return False
    for s in sentences(text):
        if s.start <= start < s.end or (start < s.start < start + len(quote)):
            sl = text[s.start:s.end].lower()
            if L.WARNING.search(sl) or L.REPORTED.search(sl):
                return False
            for c in clauses(text, s):
                if c.start <= start < c.end and L.NEGATION.search(text[c.start:c.end].lower()):
                    return False
    return True


# один ограничитель частоты на все модели и все клиенты процесса (API + фоновое обновление реестра)
_RATE_LOCK = threading.Lock()
_RATE = {"last": 0.0}

VERIFY_PROMPT = """Ты независимый проверяющий. Тебе дан текст и утверждение о нём.
Ответь ТОЛЬКО JSON: {"ok": true} если утверждение прямо подтверждается текстом, иначе {"ok": false}. Не добавляй ничего из своей памяти."""


class LLMClient:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings.load()
        self.stats = Stats()
        self._cache: dict[str, list[TextFlag]] = {}

    def _throttle(self) -> None:
        gap = 60.0 / max(self.settings.rpm, 0.1)
        with _RATE_LOCK:
            wait = _RATE["last"] + gap - time.monotonic()
            if wait > 0:
                time.sleep(wait)
                self.stats.waited_s += wait
            _RATE["last"] = time.monotonic()

    @property
    def has_verifier(self) -> bool:
        s = self.settings
        return self.enabled and bool(s.model_verify) and s.model_verify != (s.model_chat or s.model)

    def model_for(self, lang: str) -> str:
        s = self.settings
        if lang == "kk" and s.model_kk:
            return s.model_kk
        return s.model_chat or s.model

    def verify(self, text: str, claim: str) -> bool:
        """Независимая проверка второй моделью. Нет проверяющего или ошибка -> False (кандидат идёт в «Предложения»)."""
        if not self.has_verifier:
            return False
        try:
            out = self.chat(VERIFY_PROMPT, [{"role": "user", "content": f"Текст:\n{text[:4000]}\n\nУтверждение: {claim}"}],
                            max_tokens=20, model=self.settings.model_verify)
        except LLMError:
            return False
        m = _JSON.search(out or "")
        try:
            return bool(m and json.loads(m.group(0)).get("ok") is True)
        except (json.JSONDecodeError, AttributeError):
            return False

    def _post(self, req: urllib.request.Request) -> dict:
        """POST с ограничением частоты и повторами после 429/503 (Retry-After, не больше 65 с)."""
        for attempt in range(self.settings.retries + 1):
            self._throttle()
            try:
                with urllib.request.urlopen(req, timeout=self.settings.timeout) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                if e.code in (429, 503) and attempt < self.settings.retries:
                    self.stats.rate_limited += 1
                    try:
                        delay = min(float(e.headers.get("Retry-After") or 20), 65.0)
                    except ValueError:
                        delay = 20.0
                    time.sleep(delay)
                    self.stats.waited_s += delay
                    continue
                raise
        raise urllib.error.URLError("retries exhausted")

    @property
    def enabled(self) -> bool:
        return self.settings.enabled

    def extract_schemes(self, text: str) -> list[TextFlag]:
        if not self.enabled:
            return []
        if text in self._cache:
            return self._cache[text]
        s = self.settings
        body = json.dumps({
            "model": s.model,
            "temperature": 0,
            "max_tokens": 300,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                         {"role": "user", "content": f"Текст объявления:\n{text}"}],
        }).encode("utf-8")
        req = urllib.request.Request(s.base_url.rstrip("/") + "/chat/completions", data=body,
                                     headers={"Content-Type": "application/json",
                                              "Authorization": f"Bearer {s.api_key}"})
        self.stats.calls += 1
        t0 = time.perf_counter()
        try:
            data = self._post(req)
            content = data["choices"][0]["message"]["content"]
            usage = data.get("usage") or {}
            self.stats.prompt_tokens += int(usage.get("prompt_tokens") or 0)
            self.stats.completion_tokens += int(usage.get("completion_tokens") or 0)
        except (urllib.error.URLError, TimeoutError, OSError, KeyError, IndexError, ValueError, TypeError):
            self.stats.errors += 1
            return []
        finally:
            self.stats.seconds += time.perf_counter() - t0
        flags, rejected = parse_response(content, text)
        self.stats.rejected += rejected
        self.stats.accepted += len(flags)
        self._cache[text] = flags
        return flags

    def chat_lang(self, system: str, messages: list[dict], lang: str) -> str:
        """Чат с роутером: kk -> LLM_MODEL_KK, при ошибке — запасная LLM_MODEL_CHAT."""
        model = self.model_for(lang)
        try:
            return self.chat(system, messages, model=model)
        except LLMError:
            fallback = self.settings.model_chat or self.settings.model
            if model == fallback:
                raise
            return self.chat(system, messages, model=fallback)

    def chat(self, system: str, messages: list[dict], max_tokens: int = 600, model: str | None = None) -> str:
        """Свободный ответ (чат Adal AI). Ошибки не глотает: LLMError с понятным текстом."""
        if not self.enabled:
            raise LLMError("ИИ-слой не настроен: нет ключа в backend/.env")
        s = self.settings
        body = json.dumps({
            "model": model or s.model, "temperature": 0.2, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}] + messages,
        }).encode("utf-8")
        req = urllib.request.Request(s.base_url.rstrip("/") + "/chat/completions", data=body,
                                     headers={"Content-Type": "application/json",
                                              "Authorization": f"Bearer {s.api_key}"})
        self.stats.calls += 1
        try:
            data = self._post(req)
            return str(data["choices"][0]["message"]["content"]).strip()
        except urllib.error.HTTPError as e:
            self.stats.errors += 1
            raise LLMError(f"сервис ИИ ответил ошибкой {e.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            self.stats.errors += 1
            raise LLMError("сервис ИИ недоступен или не ответил вовремя") from e
        except (KeyError, IndexError, ValueError, TypeError) as e:
            self.stats.errors += 1
            raise LLMError("сервис ИИ вернул ответ в неожиданном формате") from e

    def cost_report(self, n_listings: int) -> dict:
        st, s = self.stats, self.settings
        per = lambda v: round(v / n_listings * 1000) if n_listings else None  # noqa: E731
        report = {
            "provider": s.base_url.split("//")[-1].split("/")[0] if s.base_url else None,
            "model": s.model or None,
            "listings": n_listings,
            "llm_calls": st.calls,
            "call_rate": round(st.calls / n_listings, 4) if n_listings else None,
            "errors": st.errors,
            "rejected_items": st.rejected,
            "accepted_flags": st.accepted,
            "prompt_tokens": st.prompt_tokens,
            "completion_tokens": st.completion_tokens,
            "per_1000_listings": {"llm_calls": per(st.calls), "prompt_tokens": per(st.prompt_tokens),
                                  "completion_tokens": per(st.completion_tokens),
                                  "seconds": per(st.seconds)},
            "avg_latency_s": round(max(st.seconds - st.waited_s, 0) / st.calls, 2) if st.calls else None,
            "rate_limited_retries": st.rate_limited,
            "rate_limit_rpm": s.rpm,
        }
        if s.price_in is not None and s.price_out is not None and n_listings:
            cost = (st.prompt_tokens * s.price_in + st.completion_tokens * s.price_out) / 1_000_000
            report["cost_per_1000_listings"] = round(cost / n_listings * 1000, 4)
            report["currency"] = s.currency or None
        else:
            report["cost_per_1000_listings"] = None
            report["cost_note"] = ("Цена токена не задана (LLM_PRICE_INPUT_PER_1M / LLM_PRICE_OUTPUT_PER_1M); "
                                   "стоимость = токены на 1000 объявлений × тариф провайдера.")
        return report
