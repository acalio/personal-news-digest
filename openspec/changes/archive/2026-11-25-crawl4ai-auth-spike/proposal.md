# Proposal

## Why

Need a tool that extracts text from web pages on the user's behalf, including pages behind a normal (non-MFA) login. Unknown: can Crawl4AI handle scripted login, session reuse and expiry detection, and does it survive a Cloudflare-protected paywalled site. A spike answers this before building a real tool.

## What Changes

- New Python spike (Crawl4AI) that logs in via an `on_browser_created` hook, persists `storage_state`, and reuses it on later fetches.
- Stale-session detection with one automatic re-login and retry.
- Page text returned as clean markdown for a single URL the user supplies.
- Two target sites, deliberately different:
  - Hacker News: simple form login (`acct`, `pw`), expected to pass. Proves the full pipeline.
  - The Economist: user has a subscription, personal use, one article at a time. Cloudflare challenge (`cf-mitigated: challenge`, HTTP 403 for `curl`) and multi-step login. Feasibility experiment; "blocked" is a valid, recorded outcome.
- Fallback path evaluated for blocked sites: manual headful login once, then reuse of the same `storage_state`.
- Credentials read from environment/`.env`, never committed. State files are local-only with `600` permissions.

## Capabilities

### New Capabilities
- `site-login-session`: scripted per-site login, `storage_state` persistence, session-expiry detection and re-login, manual-login fallback.
- `authenticated-page-extraction`: fetch one user-supplied URL with an active session and return its main text as markdown, with explicit failure reporting (blocked, logged out, empty).

### Modified Capabilities
<!-- none: greenfield project -->

## Impact

- New code in this repo (Python, `crawl4ai` + Playwright/Chromium dependency).
- Local secrets and state files (`.env`, `*_state.json`) must be git-ignored.
- Out of scope: MFA/SSO, captcha solving, bulk crawling, MCP wrapper, anti-bot evasion beyond Crawl4AI built-ins, redistributing scraped content. Firecrawl not used.
- Risk: site ToS and robots.txt (The Economist disallows user-facing LLM bots). User accepts this for personal use.
