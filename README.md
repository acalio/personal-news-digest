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
```
Exit 0 only when the outcome is `ok`. Sessions: `~/.c4a/<site>_state.json` (mode 600).

## Sites
Defaults in `src/c4a/sites.toml`. Override or add per site in `~/.c4a/sites.toml` (same format).
