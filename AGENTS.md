# c4a

Authenticated URL -> markdown CLI (Crawl4AI 0.9.6 + Typer). Package in `src/c4a/`: `cli.py` (Typer, only place that prints errors / sets exit codes), `core.py` (login, fetch, fetch_many, classify), `gmail.py` (Gmail -> markdown via `gog`), `sites.py` (+ shipped `sites.toml`), `sources.py` (+ shipped `sources.toml`, extensible `SOURCES` registry), `store.py` (watermarks + ledger + classifications + markdown library), `sync.py` (batch source runner), `classify.py` (batch LLM document classifier).

## Commands
- Setup: `uv sync` then `uv run playwright install chromium` (manual step, not automated).
- Test: `uv run python -m pytest tests -q` (first run is slow, ~20-60s: crawl4ai import). Single: `uv run python -m pytest tests/test_sites.py::test_defaults`.
- Run: `uv run c4a login <site> [--manual] [--warm URL]`, `uv run c4a fetch <url>`, `uv run c4a gmail fetch [--last N]` (default 10), `uv run c4a sync [--source NAME]... [--url URL]...`, `uv run c4a classify [--source NAME]... [--reclassify] [--model MODEL]`. No lint/typecheck/CI configured.
- Python must be `>=3.12,<3.14` (Crawl4AI 0.9.6 does not support 3.14; system python is 3.14, use uv's).

## Gotchas (learned the hard way, see FINDINGS.md)
- Crawl4AI 0.9.6 ignores `AsyncWebCrawler(hooks=...)`; login uses `crawler_strategy.set_hook("on_browser_created", ...)`, and with persistent context the hook gets `browser=None`, use `context`.
- `login` wipes the persistent profile first, else stale cookies hide the login form.
- State lives in `~/.c4a` (not repo; `chmod 600` is a no-op on `/mnt/c`). Never put session files or `.env` in git.
- `core.py` must stay free of import-time side effects and `sys.exit`; raise `ConfigError` subclasses, `cli.py` maps to exit 1.
- Outcome labels (`ok`, `blocked`, `logged_out_or_paywalled`, ...) are printed to stderr as `[label]`; markdown goes to stdout. Exit 0 only for `ok`.
- Economist is behind DataDome: headless fetch gets `[blocked]` when the cookie expires. Fix is human: `c4a login economist --manual --warm <article-url>` (headed browser, needs WSLg), same IP for login and fetch. Not automatable.
- Sites are data: add/override in `~/.c4a/sites.toml` (per-site override of `src/c4a/sites.toml`), no code change.
- `.env` holds real credentials (HN_*, ECONOMIST_*); never print or commit it. Real `login`/`fetch` hit live sites.

## Gmail (via gog)
- Prereq: `gog` binary installed (https://gogcli.sh/install) and authenticated once with `gog auth`. Not a `sites.toml` site, no browser/Crawl4AI.
- Keyring: gog reads `GOG_KEYRING_PASSWORD`. The wrapper reuses it if set, else runs `pass show gog/keyring` and passes only the first line to the subprocess env (never printed/persisted). gpg must be unlocked.
- `c4a gmail fetch [--last N]` prints last N unread inbox emails as markdown (subject/from/date/body, `---` between). Read-only: does not mark them read.

## Sources & Batch Sync
- Monitored sources live in `src/c4a/sources.toml` (override/add in `~/.c4a/sources.toml`). Each section has `type` (`web`, `gmail`, `rss`, or custom registered via `@register_source` in `src/c4a/sources.py`).
- `web`: fetches index `url`, extracts article links matching optional `link_pattern`, skips URLs in `~/.c4a/ledger.jsonl`, batch-fetches new articles via `core.fetch_many`.
- `gmail`: runs `query` (default `is:unread in:inbox`) + `after:<watermark>` from `~/.c4a/state.json`, saves unread email bodies as markdown.
- `rss`: fetches RSS 2.0 / Atom `url`, filters by watermark and ledger, batch-fetches new article links.
- `c4a sync [--source NAME]... [--url URL]...` saves markdown files to `~/.c4a/library/<source>/<YYYY-MM-DD>-<slug>.md` and advances per-source watermarks in `~/.c4a/state.json`.

## Agent login
- `c4a login <site> --agent` (or auto-fallback when scripted login fails / site has no selectors) uses `src/c4a/agent.py`: hand-rolled LLM loop on `openai` SDK via OpenRouter (`OPENROUTER_API_KEY` from process env, `C4A_AGENT_MODEL`, default `google/gemini-2.5-flash`).
- LLM sees only `{user}`/`{pass}` placeholders and a DOM digest without input values; success = `ok`/`ok_cookie` check, never the LLM's `done`. DOM digest pierces shadow roots (Economist login is Salesforce Lightning).
- Does NOT beat DataDome: Economist still needs `--manual --warm`.

## Workflow
- Specs/changes via OpenSpec (`openspec/`, schema spec-driven). Main specs in `openspec/specs/`; archived changes in `openspec/changes/archive/`.
- Project context (`graphify` skill, `graphify-out/`): for architecture overview read `graphify-out/GRAPH_REPORT.md`; for codebase/spec questions, relationships, or flows run `graphify query "<question>"` (`path` / `explain`) against `graphify-out/graph.json`; after code or doc changes refresh with `/graphify . --update`.

## Agent style
- Writing code: use the `ponytail` skill.
- Replies to user: use the `caveman` skill (code, commits, PRs stay normal).
