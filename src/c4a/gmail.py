"""Gmail -> markdown via the `gog` binary. No import side effects; errors are ConfigError."""
import base64, json, os, re, shutil, subprocess
from crawl4ai.html2text import CustomHTML2Text
from .sites import ConfigError

QUERY = "is:unread in:inbox"
_HTML_TAG_RE = re.compile(r"<(?:a|p|div|br|table|tr|td|ul|ol|li|h[1-6]|html|body)\b", re.I)


def _gog_env():
    """Env for gog: reuse GOG_KEYRING_PASSWORD if set, else read first line of `pass show gog/keyring`."""
    env = os.environ.copy()
    if env.get("GOG_KEYRING_PASSWORD"):
        return env
    try:
        p = subprocess.run(["pass", "show", "gog/keyring"], capture_output=True, text=True)
    except FileNotFoundError:
        raise ConfigError("`pass` not found: install it to read the gog keyring (pass show gog/keyring)")
    if p.returncode != 0 or not p.stdout.strip():
        raise ConfigError("cannot read gog keyring: ensure `pass show gog/keyring` works (gpg unlocked)")
    env["GOG_KEYRING_PASSWORD"] = p.stdout.splitlines()[0]
    return env


def _run(args, env):
    if not shutil.which("gog"):
        raise ConfigError("`gog` not found in PATH: install from https://gogcli.sh/install")
    try:
        p = subprocess.run(["gog", *args], capture_output=True, text=True, env=env)
    except FileNotFoundError:
        raise ConfigError("`gog` not found in PATH: install from https://gogcli.sh/install")
    if p.returncode != 0:
        raise ConfigError(f"gog {' '.join(args[:2])} failed: {p.stderr.strip()}")
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        raise ConfigError("gog returned non-JSON output")


def _find_part(part: dict, mime: str) -> str | None:
    if not isinstance(part, dict):
        return None
    if part.get("mimeType") == mime and not part.get("filename"):
        data = (part.get("body") or {}).get("data")
        if data:
            return base64.urlsafe_b64decode(data + "===").decode("utf-8", errors="replace")
    for sub in part.get("parts") or []:
        found = _find_part(sub, mime)
        if found:
            return found
    return None


def _html_to_md(html: str) -> str:
    h = CustomHTML2Text()
    h.body_width = 0
    h.ignore_links = False
    h.ignore_images = True
    h.single_line_break = True
    return h.handle(html).strip()


def _extract_body(msg: dict) -> str:
    payload = msg.get("payload") or {}
    html = _find_part(payload, "text/html")
    if html:
        return _html_to_md(html)
    raw = (msg.get("body") or _find_part(payload, "text/plain") or msg.get("snippet") or "").strip()
    if _HTML_TAG_RE.search(raw):
        return _html_to_md(raw)
    return raw


def _format_msg(t, body: str) -> str:
    return (
        f"# {t.get('subject', '')}\n\n"
        f"**From:** {t.get('from', '')}\n"
        f"**Date:** {t.get('date', '')}\n\n"
        f"{body}\n\n---"
    )


def fetch_messages(
    query: str = QUERY,
    after_ts: int | None = None,
    max_items: int = 10,
    account: str | None = None,
    skip_ids=(),
) -> list[dict]:
    """Fetch messages matching query (plus optional after:<epoch>), skipping known thread IDs."""
    env = _gog_env()
    q = f"{query} after:{int(after_ts)}".strip() if after_ts else query
    acct = ["--account", account] if account else []
    threads = _run(["gmail", "search", q, "--max", str(max_items), "--json", *acct], env).get("threads", [])
    skip = set(skip_ids)
    out = []
    for t in threads:
        tid = t["id"]
        if tid in skip or f"gmail:{tid}" in skip:
            continue
        msg = _run(["gmail", "get", tid, "--json", *acct], env).get("message", {})
        body = _extract_body(msg)
        out.append({
            "id": tid,
            "subject": t.get("subject", ""),
            "sender": t.get("from", ""),
            "date": t.get("date", ""),
            "markdown": _format_msg(t, body),
        })
    return out


def fetch_unread(n: int = 10) -> str:
    """Last N unread inbox emails as markdown (subject/from/date/body), separated by `---`."""
    return "\n\n".join(m["markdown"] for m in fetch_messages(QUERY, max_items=n))
