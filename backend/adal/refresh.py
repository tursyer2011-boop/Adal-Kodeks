"""Автообновление реестра и упоминаний в СМИ из открытых источников (data/sources.csv).

Правила:
- источник читается, только если robots.txt разрешает наш User-Agent; запрещённое пропускается с записью в журнал;
- никаких обходов блокировок и авторизации, только публичные RSS и страницы;
- из СМИ (type=rss) записи идут ТОЛЬКО в data/media_mentions.csv («в СМИ сообщалось, не доказано»), реестр не меняется;
- из официальных источников (type=official) статус основания меняется автоматически только при точной цитате по шаблону
  (permit / guarantee / confirmed_absent) с упоминанием ЖК из реестра; запись идёт в data/registry_auto.csv
  с пометкой «подтверждено автоматически», событие — в data/registry_log.jsonl, есть откат;
- если настроена проверяющая модель (LLM_MODEL_VERIFY), обновление принимается, только если подтвердили обе модели;
- всё сомнительное (упоминание без шаблона, несколько шаблонов, расхождение моделей) — в data/suggestions.jsonl («Предложения»);
- каждая цитата — точная подстрока текста источника, иначе отбрасывается.
"""

from __future__ import annotations

import csv
import html
import json
import re
import time
import urllib.error
import urllib.request
import urllib.robotparser
import uuid
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Callable

from .registry import Registry

USER_AGENT = "AdalKodeksBot/0.1 (+hackathon research; respects robots.txt)"
SOURCE_COLUMNS = ["source_id", "type", "name", "url", "status", "checked_at", "note"]
AUTO_COLUMNS = ["complex_id", "name_variants", "address", "land_plot", "building", "developer", "developer_bin",
                "construction_status", "basis_status", "valid_from", "valid_to", "source_ref", "document_ref", "notes"]

TEMPLATES: dict[str, re.Pattern] = {
    "confirmed_absent": re.compile(
        r"(?:без|не\s+имея|не\s+имеет|не\s+получ\w*|отсутств\w*|не\s+было)\s+(?:\w+\s+){0,3}разрешени\w+\s+на\s+привлечени\w+", re.I),
    "permit": re.compile(
        r"(?:выдан\w*|получ\w*|имеет\w*|имеется)\s+(?:\w+\s+){0,3}разрешени\w+\s+на\s+привлечени\w+\s+(?:\w+\s+){0,3}дольщик\w*"
        r"|разрешени\w+\s+на\s+привлечени\w+\s+(?:\w+\s+){0,3}дольщик\w*\s+(?:\w+\s+){0,2}(?:выдан\w*|получ\w*)", re.I),
    "guarantee": re.compile(
        r"гаранти\w+\s+(?:\w+\s+){0,2}(?:Единого\s+оператора|АО\s+[«\"]Казахстанская\s+жилищная\s+компания|КЖК|Казахстанской\s+жилищной\s+компании)", re.I),
}

Fetch = Callable[[str], str]


def _fetch(url: str, timeout: float = 20.0) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read(3_000_000)
        enc = r.headers.get_content_charset() or "utf-8"
    return raw.decode(enc, "ignore")


class Robots:
    """robots.txt по хостам; недоступный robots.txt считается разрешающим (стандартное поведение robotparser)."""

    def __init__(self, fetch: Fetch):
        self.fetch = fetch
        self.cache: dict[str, urllib.robotparser.RobotFileParser] = {}

    def allowed(self, url: str) -> bool:
        m = re.match(r"(https?://[^/]+)", url)
        if not m:
            return False
        host = m.group(1)
        if host not in self.cache:
            rp = urllib.robotparser.RobotFileParser()
            try:
                rp.parse(self.fetch(host + "/robots.txt").splitlines())
            except (urllib.error.URLError, TimeoutError, OSError, ValueError):
                rp.parse([])
            self.cache[host] = rp
        return self.cache[host].can_fetch(USER_AGENT, url)


@dataclass
class Item:
    source_id: str
    source_type: str
    source_name: str
    url: str
    title: str
    text: str
    date: str


def _clean(s: str) -> str:
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s or "", flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def _date(s: str | None) -> str:
    if s:
        try:
            return parsedate_to_datetime(s).date().isoformat()
        except (TypeError, ValueError):
            m = re.search(r"\d{4}-\d{2}-\d{2}", s)
            if m:
                return m.group(0)
    return date.today().isoformat()


def parse_rss(xml_text: str, src: dict) -> list[Item]:
    out = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return out
    for it in root.iter("item"):
        link = (it.findtext("link") or "").strip()
        if not link:
            continue
        title = _clean(it.findtext("title") or "")
        desc = _clean(it.findtext("description") or "")
        out.append(Item(src["source_id"], src["type"], src["name"], link, title, f"{title}. {desc}".strip(), _date(it.findtext("pubDate"))))
    return out


DETAIL = re.compile(r"/press/news/details/\d+")


def parse_official_list(page: str, base_url: str) -> list[str]:
    host = re.match(r"(https?://[^/]+)", base_url).group(1)
    path = re.search(r"(/org/[^/]+)/press/news", base_url)
    prefix = path.group(1) if path else ""
    links = []
    for m in DETAIL.finditer(page):
        u = f"{host}{prefix}{m.group(0)}?lang=ru"
        if u not in links:
            links.append(u)
    return links


def find_mentions(text: str, registry: Registry) -> list[tuple[str, str]]:
    """(complex_id, цитата-предложение) для ЖК из реестра (без синтетических), названных в тексте."""
    from .extract import sentences

    out: list[tuple[str, str]] = []
    sents = [text[s.start:s.end] for s in sentences(text)]
    for c in registry:
        if c.synthetic:
            continue
        names = [n for n in c.names if len(n) >= 4 and not n.lower().startswith(("жк ", "тк "))]
        for n in names:
            rx = re.compile(rf"(?<![\w-]){re.escape(n)}(?![\w-])", re.I)
            hit = next((s for s in sents if rx.search(s)), None)
            if hit:
                if hit in text:
                    out.append((c.complex_id, hit.strip()))
                break
    return out


def classify(quote: str) -> list[str]:
    return [k for k, rx in TEMPLATES.items() if rx.search(quote)]


class Store:
    def __init__(self, data: Path):
        self.data = Path(data)
        self.log = self.data / "registry_log.jsonl"
        self.sugg = self.data / "suggestions.jsonl"
        self.auto = self.data / "registry_auto.csv"
        self.media = self.data / "media_mentions.csv"
        self.state = self.data / "refresh_state.json"
        self.sources = self.data / "sources.csv"

    def read_state(self) -> dict:
        if self.state.exists():
            return json.loads(self.state.read_text(encoding="utf-8"))
        return {"last_run": None, "seen": []}

    def write_state(self, st: dict) -> None:
        st["seen"] = st["seen"][-3000:]
        self.state.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")

    def append(self, path: Path, obj: dict) -> None:
        with path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")

    def read_jsonl(self, path: Path) -> list[dict]:
        if not path.exists():
            return []
        return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]

    def read_sources(self) -> list[dict]:
        with self.sources.open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    def add_media(self, row: dict) -> None:
        new = not self.media.exists()
        with self.media.open("a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["complex_id", "outlet", "title", "url", "date", "quote", "comment"])
            if new:
                w.writeheader()
            w.writerow(row)

    def media_urls(self) -> set[tuple[str, str]]:
        if not self.media.exists():
            return set()
        with self.media.open(encoding="utf-8-sig", newline="") as f:
            return {(r.get("complex_id", ""), r.get("url", "")) for r in csv.DictReader(f)}

    def add_auto(self, row: dict) -> None:
        new = not self.auto.exists()
        with self.auto.open("a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=AUTO_COLUMNS)
            if new:
                w.writeheader()
            w.writerow(row)

    def rollback(self, log_id: str) -> bool:
        ev = next((e for e in self.read_jsonl(self.log) if e.get("id") == log_id and e.get("type") == "auto_update"), None)
        if not ev or any(e.get("type") == "rollback" and e.get("of") == log_id for e in self.read_jsonl(self.log)):
            return False
        if self.auto.exists():
            with self.auto.open(encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            keep = [r for r in rows if r.get("document_ref") != f"auto:{log_id}"]
            with self.auto.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=AUTO_COLUMNS)
                w.writeheader()
                w.writerows(keep)
        self.append(self.log, {"id": uuid.uuid4().hex[:10], "type": "rollback", "of": log_id,
                               "complex_id": ev["complex_id"], "ts": datetime.now().isoformat(timespec="seconds")})
        return True


def run_once(data: Path, registry: Registry, llm=None, fetch: Fetch = _fetch, max_details: int = 5,
             delay: float = 1.0) -> dict:
    """Один проход по источникам. Возвращает сводку."""
    st = Store(data)
    state = st.read_state()
    seen = set(state["seen"])
    robots = Robots(fetch)
    now = datetime.now().isoformat(timespec="seconds")
    today = date.today().isoformat()
    summary = {"items": 0, "media_added": 0, "auto_updates": 0, "suggestions": 0, "skipped_robots": 0, "errors": 0}
    known_media = st.media_urls()

    def log(ev: dict) -> None:
        ev.setdefault("id", uuid.uuid4().hex[:10])
        ev.setdefault("ts", now)
        st.append(st.log, ev)

    def suggest(ev: dict) -> None:
        ev.setdefault("id", uuid.uuid4().hex[:10])
        ev.setdefault("ts", now)
        st.append(st.sugg, ev)
        summary["suggestions"] += 1

    for src in st.read_sources():
        if src.get("status") != "ok" or not src.get("url"):
            continue
        url = src["url"]
        if not robots.allowed(url):
            log({"type": "skip_robots", "source_id": src["source_id"], "url": url, "reason": "robots.txt запрещает"})
            summary["skipped_robots"] += 1
            continue
        try:
            body = fetch(url)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            log({"type": "error", "source_id": src["source_id"], "url": url, "reason": type(e).__name__})
            summary["errors"] += 1
            continue
        items: list[Item] = []
        if src["type"] == "rss":
            items = [i for i in parse_rss(body, src) if i.url not in seen]
        elif src["type"] == "official":
            for link in [u for u in parse_official_list(body, url) if u not in seen][:max_details]:
                if not robots.allowed(link):
                    log({"type": "skip_robots", "source_id": src["source_id"], "url": link, "reason": "robots.txt запрещает"})
                    summary["skipped_robots"] += 1
                    continue
                time.sleep(delay)  # Crawl-delay
                try:
                    page = fetch(link)
                except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
                    log({"type": "error", "source_id": src["source_id"], "url": link, "reason": type(e).__name__})
                    summary["errors"] += 1
                    continue
                text = _clean(page)
                title = _clean(re.search(r"<title>(.*?)</title>", page, re.S | re.I).group(1)) if re.search(r"<title>", page, re.I) else link
                items.append(Item(src["source_id"], "official", src["name"], link, title, text, today))
        summary["items"] += len(items)

        for it in items:
            seen.add(it.url)
            for cid, quote in find_mentions(it.text, registry):
                if quote not in it.text:  # цитата обязана быть точной подстрокой
                    log({"type": "drop_quote", "url": it.url, "complex_id": cid, "reason": "цитата не подстрока текста"})
                    continue
                if it.source_type == "rss":
                    if (cid, it.url) in known_media:
                        continue
                    st.add_media({"complex_id": cid, "outlet": it.source_name, "title": it.title[:300], "url": it.url,
                                  "date": it.date, "quote": quote[:500],
                                  "comment": "добавлено автоматически; в СМИ сообщалось, не доказано"})
                    known_media.add((cid, it.url))
                    log({"type": "media_added", "complex_id": cid, "url": it.url, "quote": quote[:500], "source_id": it.source_id})
                    summary["media_added"] += 1
                    continue
                # официальный источник
                kinds = classify(quote)
                if len(kinds) != 1:
                    suggest({"complex_id": cid, "url": it.url, "quote": quote[:500], "source_id": it.source_id,
                             "reason": "упоминание без шаблона статуса" if not kinds else f"несколько шаблонов: {', '.join(kinds)}"})
                    continue
                new_status = kinds[0]
                if llm is not None and getattr(llm, "has_verifier", False):
                    claim = f"В тексте сказано, что у ЖК со статусом {new_status}: «{quote}»"
                    if not llm.verify(it.text, claim):
                        suggest({"complex_id": cid, "url": it.url, "quote": quote[:500], "source_id": it.source_id,
                                 "candidate": new_status, "reason": "проверяющая модель не подтвердила"})
                        continue
                cx = registry.get(cid)
                cur = cx.record_at(it.date) if cx else None
                if cur and cur.basis_status == new_status:
                    log({"type": "confirmed", "complex_id": cid, "field": "basis_status", "value": new_status,
                         "url": it.url, "quote": quote[:500]})
                    continue
                log_id = uuid.uuid4().hex[:10]
                raw = cur.raw if cur else {}
                st.add_auto({
                    "complex_id": cid, "name_variants": "|".join(cx.names) if cx else "",
                    "address": raw.get("address", ""), "land_plot": raw.get("land_plot", ""), "building": raw.get("building", ""),
                    "developer": cx.developer if cx else "", "developer_bin": cx.developer_bin if cx else "",
                    "construction_status": cur.construction_status if cur else "unknown", "basis_status": new_status,
                    "valid_from": it.date, "valid_to": "", "source_ref": f"{it.url} (обращение {today})",
                    "document_ref": f"auto:{log_id}", "notes": f"подтверждено автоматически по шаблону {new_status}: «{quote[:300]}»",
                })
                log({"id": log_id, "type": "auto_update", "complex_id": cid, "field": "basis_status",
                     "old": cur.basis_status if cur else "unknown", "new": new_status, "url": it.url, "quote": quote[:500],
                     "note": "подтверждено автоматически"})
                summary["auto_updates"] += 1

    state["seen"] = list(seen)
    state["last_run"] = now
    state["last_summary"] = summary
    st.write_state(state)
    return summary
