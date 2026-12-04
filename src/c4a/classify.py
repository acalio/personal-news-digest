"""Batch LLM classification of downloaded markdown documents via OpenRouter."""
import asyncio, json, os, re, sys, tomllib
from dataclasses import dataclass
from datetime import datetime, timezone
from importlib.resources import files
from pathlib import Path
from openai import AsyncOpenAI
from .sites import STATE_DIR, ConfigError
from .sources import load_sources
from .store import load_classifications, load_ledger_entries, save_classifications

TOPICS = ("gen_ai", "data_science_eng", "software_eng", "tech_business", "geopolitics_econ", "science_hardware", "culture_misc", "noise")
READING_TYPES = ("deep_dive", "brief", "roundup", "essay", "repo_tool", "skip")
PRIORITIES = ("high", "medium", "low", "skip")

DECISIONS_URL = "https://openrouter.ai/api/alpha/decisions"
QUESTIONS = {
    "topic": {
        "type": "choice",
        "instructions": "Which topic best describes the document?",
        "criteria": {
            "gen_ai": "Generative AI, LLMs, agents, MCP, evals, prompting, foundation models",
            "data_science_eng": "Data engineering, data pipelines, analytics, databases, classical ML, statistics",
            "software_eng": "Software engineering, programming languages, kernels, infrastructure, architecture, engineering management",
            "tech_business": "Tech industry, startups, semiconductors, companies, AI business, tech policy and regulation",
            "geopolitics_econ": "Macroeconomics, finance, taxes, elections, public policy, geopolitics, armed conflicts",
            "science_hardware": "Science, physics, space, biomedicine, health, mathematics, robotics, hardware, electronics",
            "culture_misc": "Culture, history, music, games, lifestyle, society, general reading",
            "noise": "Promotional emails, subscription discounts, Black Friday offers, gift guides, section index pages, login or legal/service pages",
        },
    },
    "reading_type": {
        "type": "choice",
        "instructions": "What reading format is this document?",
        "criteria": {
            "deep_dive": "Long-form technical article, tutorial, research paper, or in-depth analysis",
            "brief": "Single short news item, announcement, or brief article",
            "roundup": "Multi-item newsletter, weekly digest, or curated link roundup",
            "essay": "Opinion piece, editorial, book excerpt, or personal reflection",
            "repo_tool": "Code repository, software library, release notes, emulator, or technical documentation",
            "skip": "Not substantive reading: promotional discount email, gift guide, bare section index, legal/apply/service page",
        },
    },
    "priority": {
        "type": "choice",
        "instructions": "What reading priority should this document have for an AI, data, and software engineer?",
        "criteria": {
            "high": "Substantive gen_ai, data_science_eng, or software_eng content with high technical or analytical value",
            "medium": "Interesting tech_business, science_hardware, essay, or geopolitics_econ content worth reading",
            "low": "Culture, miscellaneous, minor news, or niche curiosity",
            "skip": "Noise, promotional/discount email, gift guide, or non-article service/index page",
        },
    },
}


@dataclass(frozen=True)
class ClassifyConfig:
    model: str = "typesafe/jev-1.14"
    concurrency: int = 8
    max_chars: int = 3500


def load_classify_config(user_file=None, model: str | None = None) -> ClassifyConfig:
    raw = tomllib.loads(files("c4a").joinpath("sources.toml").read_text(encoding="utf-8")).get("classify", {})
    uf = Path(user_file) if user_file else STATE_DIR / "sources.toml"
    if uf.exists():
        try:
            raw = {**raw, **tomllib.loads(uf.read_text(encoding="utf-8")).get("classify", {})}
        except tomllib.TOMLDecodeError as e:
            raise ConfigError(f"invalid TOML in {uf}: {e}")
    return ClassifyConfig(
        model=model or raw.get("model", "typesafe/jev-1.14"),
        concurrency=int(raw.get("concurrency", 8)),
        max_chars=int(raw.get("max_chars", 3500)),
    )


def clean_text(md: str, max_chars: int = 3500) -> str:
    s = re.sub(r"\[([^\]]*)\]\([^)]+\)", r"\1", md)
    s = re.sub(r"https?://\S+", "", s)
    s = re.sub(r"[\u200b-\u200d\ufeff\u00ad\u034f]+", "", s)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s).strip()
    return s[:max_chars]


def parse_classification(raw: str | dict) -> dict:
    if isinstance(raw, str):
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        data = json.loads(m.group(0) if m else raw)
    else:
        data = raw
    ans = data.get("answers") if isinstance(data.get("answers"), dict) else data
    pick = lambda k: v.get("choice") if isinstance(v := ans.get(k), dict) else v
    topic = pick("topic") if pick("topic") in TOPICS else "culture_misc"
    rtype = pick("reading_type") if pick("reading_type") in READING_TYPES else ("skip" if topic == "noise" else "brief")
    prio = "skip" if (topic == "noise" or rtype == "skip") else (pick("priority") if pick("priority") in PRIORITIES else "low")
    raw_tags = data.get("tags") or [k for k, v in ans.items() if isinstance(v, dict) and v.get("type") == "noul" and (v.get("noul") or 0) >= 0.5]
    tags = [str(t).strip().lower() for t in raw_tags if str(t).strip()][:5]
    summary = str(data.get("summary") or "").strip()
    return {"topic": topic, "reading_type": rtype, "priority": prio, "tags": tags, "summary": summary}


def format_report(rows: list[dict]) -> str:
    if not rows:
        return "No classified documents."
    lines = ["## By Priority"]
    for p in PRIORITIES:
        grp = [r for r in rows if r.get("priority") == p]
        if not grp:
            continue
        lines.append(f"\n### {p.upper()} ({len(grp)})")
        for r in grp:
            summary = f" — {r['summary']}" if r.get("summary") else ""
            lines.append(f"- [{r.get('topic')}/{r.get('reading_type')}] ({r.get('source')}) {r.get('title')}{summary}")
    lines.append("\n## By Topic")
    for t in TOPICS:
        grp = [r for r in rows if r.get("topic") == t]
        if not grp:
            continue
        lines.append(f"\n### {t} ({len(grp)})")
        for r in grp:
            lines.append(f"- [{r.get('priority')}/{r.get('reading_type')}] ({r.get('source')}) {r.get('title')}")
    return "\n".join(lines)


async def classify_all(
    *,
    only_sources=(),
    reclassify: bool = False,
    model: str | None = None,
    root: Path | None = None,
    user_file=None,
    client=None,
    log=lambda m: print(m, file=sys.stderr),
) -> tuple[list[dict], str]:
    sources = load_sources(user_file)
    for name in only_sources:
        if name not in sources and name != "manual":
            raise ConfigError(f"unknown source '{name}'; configured: {', '.join(sources)}")
    cfg = load_classify_config(user_file, model=model)
    if client is None:
        key = os.environ.get("OPENROUTER_API_KEY")
        if not key:
            raise ConfigError("missing env vars: OPENROUTER_API_KEY")
        client = AsyncOpenAI(base_url="https://openrouter.ai/api/v1", api_key=key)

    entries = load_ledger_entries(root)
    if only_sources:
        entries = [e for e in entries if e.get("source") in only_sources]
    existing = load_classifications(root)
    todo = [e for e in entries if reclassify or e["key"] not in existing]

    sem = asyncio.Semaphore(cfg.concurrency)
    new_rows: list[dict] = []

    async def _one(entry: dict):
        p = Path(entry["path"])
        if not p.exists():
            log(f"[classify] missing file: {p}")
            return
        body = clean_text(p.read_text(encoding="utf-8", errors="replace"), cfg.max_chars)
        header = f"Source: {entry.get('source', '')}\nTitle: {entry.get('title', '')}\nSender: {entry.get('sender', '')}\n\n"
        async with sem:
            try:
                resp = await client.post(
                    DECISIONS_URL,
                    body={"model": cfg.model, "state": header + body, "questions": QUESTIONS},
                    cast_to=dict,
                )
                parsed = parse_classification(resp)
            except Exception as e:
                log(f"[classify] {entry['key']} error: {e}")
                return
        new_rows.append({
            "key": entry["key"],
            "source": entry.get("source", ""),
            "path": entry["path"],
            "title": entry.get("title", ""),
            **parsed,
            "model": cfg.model,
            "ts": datetime.now(timezone.utc).isoformat(),
        })

    if todo:
        await asyncio.gather(*(_one(e) for e in todo))
        if new_rows:
            existing = save_classifications(new_rows, root)

    selected_keys = {e["key"] for e in entries}
    visible = [r for k, r in existing.items() if k in selected_keys]
    return new_rows, format_report(visible)
