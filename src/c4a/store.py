"""URL normalization, watermark state (state.json), append-only ledger (ledger.jsonl), and markdown storage."""
import json, re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from . import sites

DROP_PARAMS = {"fbclid", "gclid"}


def normalize_url(url: str) -> str:
    s = urlsplit(url.strip())
    q = [(k, v) for k, v in parse_qsl(s.query, keep_blank_values=True) if not k.lower().startswith("utm_") and k.lower() not in DROP_PARAMS]
    path = s.path or "/"
    return urlunsplit((s.scheme.lower(), s.netloc.lower(), path, urlencode(q), ""))


def _base(root: Path | None) -> Path:
    d = Path(root) if root else sites.STATE_DIR
    d.mkdir(mode=0o700, exist_ok=True)
    return d


def load_ledger_entries(root: Path | None = None) -> list[dict]:
    p = _base(root) / "ledger.jsonl"
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_ledger(root: Path | None = None) -> set[str]:
    return {r["key"] for r in load_ledger_entries(root)}


def load_classifications(root: Path | None = None) -> dict[str, dict]:
    p = _base(root) / "classifications.jsonl"
    if not p.exists():
        return {}
    return {r["key"]: r for line in p.read_text(encoding="utf-8").splitlines() if line.strip() and (r := json.loads(line))}


def save_classifications(rows: list[dict], root: Path | None = None) -> dict[str, dict]:
    merged = load_classifications(root)
    for r in rows:
        merged[r["key"]] = r
    p = _base(root) / "classifications.jsonl"
    p.write_text("".join(json.dumps(v) + "\n" for v in merged.values()), encoding="utf-8")
    return merged


def append_ledger(key: str, source: str, path: str, root: Path | None = None, **meta):
    p = _base(root) / "ledger.jsonl"
    row = {"key": key, "source": source, "path": str(path), "ts": datetime.now(timezone.utc).isoformat(), **meta}
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")


def get_watermark(source: str, root: Path | None = None) -> int | None:
    p = _base(root) / "state.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8")).get(source, {}).get("watermark")


def set_watermark(source: str, watermark: int, root: Path | None = None):
    p = _base(root) / "state.json"
    data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    data[source] = {"watermark": int(watermark), "updated_at": datetime.now(timezone.utc).isoformat()}
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (s[:60].rstrip("-") or "doc")


def save_doc(source: str, key: str, title: str, markdown: str, root: Path | None = None, ledger: set[str] | None = None, **meta) -> Path | None:
    seen = ledger if ledger is not None else load_ledger(root)
    if key in seen:
        return None
    base = _base(root)
    lib = base / "library" / source
    lib.mkdir(parents=True, exist_ok=True)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    slug = _slug(title or key.split(":", 1)[-1])
    dest = lib / f"{day}-{slug}.md"
    i = 2
    while dest.exists():
        dest = lib / f"{day}-{slug}-{i}.md"
        i += 1
    dest.write_text(markdown, encoding="utf-8")
    append_ledger(key, source, str(dest), root=base, title=title, **meta)
    seen.add(key)
    return dest
