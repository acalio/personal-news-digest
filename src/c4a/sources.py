"""Extensible source definitions and handlers (web, gmail, rss, ...)."""
import re, sys, tomllib, urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from importlib.resources import files
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from . import core, gmail
from .sites import STATE_DIR, ConfigError
from .store import normalize_url, save_doc

SOURCES: dict[str, tuple[tuple[str, ...], object]] = {}


def register_source(type_name: str, required: tuple[str, ...] = ()):
    """Register a source handler `async def fn(src, *, watermark, ledger, sites, root, concurrency, log) -> list[Path]`."""
    def deco(fn):
        SOURCES[type_name] = (tuple(required), fn)
        return fn
    return deco


@dataclass(frozen=True)
class Source:
    name: str
    type: str
    url: str = ""
    query: str = "is:unread in:inbox"
    link_pattern: str = ""
    account: str = ""
    max_items: int = 20
    extra: dict = field(default_factory=dict)


_KNOWN_FIELDS = {"type", "url", "query", "link_pattern", "account", "max_items"}


def _parse(text: str, origin: str) -> dict[str, Source]:
    try:
        raw = tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"invalid TOML in {origin}: {e}")
    out = {}
    for name, d in raw.items():
        if name == "classify":
            continue
        if not isinstance(d, dict) or "type" not in d:
            raise ConfigError(f"source '{name}': missing type ({origin})")
        stype = d["type"]
        if stype not in SOURCES:
            raise ConfigError(f"source '{name}': unknown type '{stype}' ({origin}); registered: {', '.join(SOURCES)}")
        req, _ = SOURCES[stype]
        miss = [k for k in req if not d.get(k)]
        if miss:
            raise ConfigError(f"source '{name}': missing {miss[0]} ({origin})")
        if d.get("link_pattern"):
            try:
                re.compile(d["link_pattern"])
            except re.error as e:
                raise ConfigError(f"source '{name}': invalid link_pattern ({origin}): {e}")
        known = {k: v for k, v in d.items() if k in _KNOWN_FIELDS}
        extra = {k: v for k, v in d.items() if k not in _KNOWN_FIELDS}
        out[name] = Source(name=name, **known, extra=extra)
    return out


def load_sources(user_file=None) -> dict[str, Source]:
    sources = _parse(files("c4a").joinpath("sources.toml").read_text(encoding="utf-8"), "default")
    user_file = Path(user_file) if user_file else STATE_DIR / "sources.toml"
    if user_file.exists():
        sources.update(_parse(user_file.read_text(encoding="utf-8"), str(user_file)))
    return sources


class _LinkParser(HTMLParser):
    def __init__(self, base_url: str):
        super().__init__()
        self.base = base_url
        self.links: list[tuple[str, str]] = []
        self._href = None
        self._text: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self._href = urljoin(self.base, href.strip())
                self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join("".join(self._text).split())))
            self._href = None


def extract_links(html: str, base_url: str, pattern: str = "") -> list[tuple[str, str]]:
    p = _LinkParser(base_url)
    p.feed(html)
    rx = re.compile(pattern) if pattern else None
    base_norm = normalize_url(base_url)
    seen, out = set(), []
    for u, title in p.links:
        if urlsplit(u).scheme not in ("http", "https"):
            continue
        if rx and not rx.search(u):
            continue
        norm = normalize_url(u)
        if norm == base_norm or norm in seen:
            continue
        seen.add(norm)
        out.append((u, title))
    return out


async def _acquire_urls(src: Source, candidates: list[tuple[str, str]], *, ledger: set[str], sites: dict, root: Path | None, concurrency: int, log) -> list[Path]:
    todo = []
    for url, title in candidates:
        norm = normalize_url(url)
        if f"url:{norm}" not in ledger:
            todo.append((url, norm, title))
        if len(todo) >= src.max_items:
            break
    if not todo:
        return []
    fetched = await core.fetch_many([u for u, _, _ in todo], sites, concurrency=concurrency, log=log)
    saved = []
    for url, norm, title in todo:
        outcome, md = fetched.get(url, (core.Outcome.FAILED, ""))
        if outcome != core.Outcome.OK:
            log(f"[{src.name}] {url} [{outcome}]")
            continue
        p = save_doc(src.name, f"url:{norm}", title or norm, md, root=root, ledger=ledger, url=url)
        if p:
            saved.append(p)
    return saved


@register_source("gmail")
async def _run_gmail(src: Source, *, watermark: int | None, ledger: set[str], sites: dict, root: Path | None, concurrency: int = 4, log=lambda m: print(m, file=sys.stderr)) -> list[Path]:
    msgs = gmail.fetch_messages(
        query=src.query,
        after_ts=watermark,
        max_items=src.max_items,
        account=src.account or None,
        skip_ids=ledger,
    )
    saved = []
    for m in msgs:
        p = save_doc(src.name, f"gmail:{m['id']}", m["subject"] or m["id"], m["markdown"], root=root, ledger=ledger, sender=m["sender"], date=m["date"])
        if p:
            saved.append(p)
    return saved


@register_source("web", required=("url",))
async def _run_web(src: Source, *, watermark: int | None, ledger: set[str], sites: dict, root: Path | None, concurrency: int = 4, log=lambda m: print(m, file=sys.stderr)) -> list[Path]:
    outcome, html = await core.fetch_html(src.url, sites, log=log)
    if outcome != core.Outcome.OK:
        raise RuntimeError(f"source '{src.name}' index fetch failed [{outcome}]")
    candidates = extract_links(html, src.url, src.link_pattern)
    return await _acquire_urls(src, candidates, ledger=ledger, sites=sites, root=root, concurrency=concurrency, log=log)


def _parse_date_ts(text: str) -> int | None:
    if not text:
        return None
    for fn in (parsedate_to_datetime, lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))):
        try:
            dt = fn(text.strip())
            return int(dt.timestamp()) if dt.tzinfo else None
        except Exception:
            pass
    return None


def _fetch_feed_xml(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "c4a/0.1"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_feed(xml_text: str, watermark: int | None = None) -> list[tuple[str, str]]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise RuntimeError(f"invalid feed XML: {e}")
    out = []
    for item in root.iter():
        tag = item.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        title, link, pub = "", "", ""
        for ch in item:
            ctag = ch.tag.split("}")[-1]
            if ctag == "title" and ch.text:
                title = ch.text.strip()
            elif ctag == "link":
                link = (ch.attrib.get("href") or ch.text or "").strip() or link
            elif ctag in ("pubDate", "updated", "published") and ch.text and not pub:
                pub = ch.text.strip()
        if not link:
            continue
        ts = _parse_date_ts(pub)
        if watermark and ts and ts <= watermark:
            continue
        out.append((link, title))
    return out


@register_source("rss", required=("url",))
async def _run_rss(src: Source, *, watermark: int | None, ledger: set[str], sites: dict, root: Path | None, concurrency: int = 4, log=lambda m: print(m, file=sys.stderr)) -> list[Path]:
    xml_text = _fetch_feed_xml(src.url)
    candidates = parse_feed(xml_text, watermark=watermark)
    return await _acquire_urls(src, candidates, ledger=ledger, sites=sites, root=root, concurrency=concurrency, log=log)
