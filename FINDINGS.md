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

## Agent login (LLM) - added
`c4a login <site> --agent`: hand-rolled loop on `openai` SDK via OpenRouter (`google/gemini-2.5-flash`). HN and Economist: `login ok`. `browser-use` rejected (~25 deps, pydantic downgrade).
- Economist login form is in shadow DOM (Salesforce Lightning): DOM digest must pierce shadow roots, else the agent sees only links.
- Agent does not beat DataDome: fetch still needs `--manual --warm`.

## Digest pipeline exploration - 2026-11-27
Goal: intercept signals (email + sources) since the last run, store text locally, score with a fast model, email a digest. Design captured in `openspec/changes/digest-pipeline/`. Verdict: **new layer, no refactor**; existing modules stay.

### gog (v0.48.1) findings
- `gog gmail get --sanitize-content` **removes HTTP(S) URLs** -> useless for link discovery. Use `--format=full` (raw MIME) + stdlib `email`/`html.parser`.
- `gog gmail search` supports Gmail query syntax (`newer_than:`, `after:`), `--ids-only` (skips per-thread body fetch), `--all`, `--count`, `--oldest`.
- `--account` (or `GOG_ACCOUNT`/a single stored token) is required; otherwise `missing --account`.
- `gog gmail send` exists -> email notify with **no SMTP and no new dependency**. `--gmail-no-send` is the safety switch.

### Cursor / dedupe
- `is:unread` is a **broken cursor**: reading a mail in Gmail makes it vanish from the next run without ever being processed.
- Use watermark (`newer_than` lookback covering missed runs) + append-only ledger for idempotency. `--ids-only` first, `get` only for new thread ids.
- Exclude c4a's own digest email from the query, else the next run eats its own notification (loop).
- One ledger with typed keys: `gmail:<thread-id>` (thread processed) and `url:<canonical>` (article stored). URL-only dedupe re-reads link-less emails every run.
- Canonical key: pre-filter on normalized raw URL (strip `utm_*`/`fbclid`/`gclid`/fragment), ledger on the **final** URL after the crawler follows tracking redirects.

### Crawl4AI batching
- `core._get` opens one `AsyncWebCrawler` per URL; at 40 candidates that is 40 browser launches. Group by site, **one crawler per site** (`storage_state` is per-site), `asyncio.gather` + `Semaphore`.
- Re-login/retry must happen once per site, not per URL.

### Triage
- One score collapses the two signals the user actually wants: `read` (worth reading) and `write` (worth writing about). Use two integer axes 0-5.
- Without an interest profile the fast model says "interesting" to everything: profile is mandatory config, not optional.
- Fixed anchors (0/3/5) or scores drift between runs. `why` per item is the only debug lever.
- Batch 10-20 docs, truncated text (~3-4k chars): ~10x cheaper than one call per doc.
- Email/web content is hostile: prompt-injection sink. Delimit content as data; triage output must not trigger actions.

### Storage / deps
- Files (`~/.c4a/library/<source>/`) + `ledger.jsonl`; no DB at this volume. RSS with stdlib `xml.etree`, no `feedparser`. LLM reuses `openai`/OpenRouter.

### Naming
- `core.classify` (extraction outcome) collides with "classify" the triage. Rename to `outcome_of`.

### Open
- `write` = "I'd write a piece" vs "worth sharing with the team"; concrete RSS list; digest format (plain vs HTML); feedback loop/calibration; scheduling (cron/systemd, outside the app).
