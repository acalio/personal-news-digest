# Findings: Crawl4AI auth spike

Crawl4AI 0.9.6, Python 3.12, WSL2. Code: `src/c4a/`, tests: `tests/`. Sessions: `~/.c4a/<site>_state.json` (mode 600).

## Results

| Site | Approach | Outcome |
|---|---|---|
| Hacker News | scripted login hook -> `storage_state` -> reuse | Works. Re-login after expired session works (once, then retry). |
| The Economist | (a) scripted login headless, then fetch | Login OK (`sid_Client` cookie). Fetch **blocked**: `DataDome captcha`, HTTP 403. |
| The Economist | (b) `enable_stealth`, `magic`, `simulate_user`, headless and headed | **Blocked**, same error. |
| The Economist | (c) manual headed login + solve captcha on the article, save state, headless reuse | **Works.** Full article extracted twice in a row (`[ok]`, ~9 KB markdown, "Premium" subscription visible). |
| The Economist | (d) real Chrome via CDP | Not needed. |

## Why (c) works
The human solves DataDome once; the resulting `datadome` and `__cf_bm` cookies land in `storage_state`. Headless Crawl4AI with that state passes. Expect it to expire (cookie lifetime, IP or fingerprint change): rerun
`uv run c4a login economist --manual --warm <article-url>`.

## Gotchas
- Crawl4AI 0.9.6 ignores `AsyncWebCrawler(hooks=...)` (docs are wrong). Use `crawler.crawler_strategy.set_hook(...)`.
- With `use_persistent_context`, the `on_browser_created` hook gets `browser=None`; use the `context` kwarg.
- Reusing a persistent profile hides the login form (already logged in). The login wipes the profile first.
- `chmod 600` is a no-op on `/mnt/c`; state lives in `~/.c4a`.
- Economist login is a separate host (`myaccount.economist.com`, Salesforce), form `input[name=username|password]`, button text "Log in".
- Pruning filter keeps account header and "related" links on Economist; HN nav needs `excluded_selector`.
- Not verified: Economist `paywall` marker (`"Subscribe to read"`) is a guess; a logged-out article was never fetched. HN bad-credentials path was skipped on request (user waived).

## Recommendation
Graduate to a real tool with: Playwright/Crawl4AI fetch, per-site config, `storage_state` in `~/.c4a`, and a `--manual` refresh for DataDome-protected sites. Then wrap as an MCP server (separate change). Anti-bot sites will need periodic human refresh: this is not fully unattended.
