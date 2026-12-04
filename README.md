# c4a

Authenticated URL -> markdown via Crawl4AI. Login once, reuse the session.

## Install
```
uv sync
uv run playwright install chromium
cp .env.example .env   # fill HN_USER, HN_PASS, ...
```

## Use
```
uv run c4a login hn
uv run c4a login economist --manual --warm <article-url>   # human login + captcha
uv run c4a fetch <url>                                      # markdown on stdout, [outcome] on stderr
uv run c4a sync                                             # batch-fetch all sources in sources.toml
uv run c4a sync --source inbox --url https://example.com/a  # filter sources / add manual URLs
```
Exit 0 only when the outcome is `ok`. Sessions: `~/.c4a/<site>_state.json` (mode 600).

## Sites & Sources
- Login config: defaults in `src/c4a/sites.toml`, override in `~/.c4a/sites.toml`.
- Monitored sources (`web`, `gmail`, `rss`): defaults in `src/c4a/sources.toml`, override in `~/.c4a/sources.toml`.
- Batch sync saves markdown to `~/.c4a/library/<source>/`, tracks watermarks in `~/.c4a/state.json`, and deduplicates in `~/.c4a/ledger.jsonl`.
