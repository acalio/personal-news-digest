# Design

## Context

Greenfield, empty repo. See proposal.md for motivation. Facts verified by read-only probing:
- Hacker News `/login`: plain POST form, fields `acct`, `pw`, submit input. No JS, no captcha.
- The Economist: `curl` gets HTTP 403 with `cf-mitigated: challenge` (Cloudflare Turnstile) before any login. robots.txt disallows user-facing LLM bots.
- Crawl4AI supports `on_browser_created` hooks, `storage_state` (file or dict), `use_persistent_context` + `user_data_dir`, and `session_id`.

## Goals / Non-Goals

**Goals:**
- Prove login-once, reuse, expiry-recovery pipeline on HN.
- Learn whether Crawl4AI can read a paid Economist article, and record the answer either way.
- Keep the code small enough to throw away or grow.

**Non-Goals:**
- MFA/SSO, captcha solving, bulk crawl, MCP server, generic LLM-driven form discovery.

## Decisions

1. **`storage_state` file per site over `user_data_dir` only.** A JSON file is explicit, inspectable, deletable to force re-login, and portable. `user_data_dir` kept as optional extra for Economist (browser fingerprint continuity). Alternative: persistent profile alone; rejected as opaque and harder to invalidate.
2. **Per-site config in a small Python dict/TOML (login URL, selectors, logged-in indicator, env var names).** Deterministic and free. Alternative: LLM finds the form; rejected for cost and unpredictability on a spike.
3. **Credentials from env / git-ignored `.env`.** Alternatives: OS keyring (more setup), config file (leak risk). Revisit keyring if the tool outlives the spike.
4. **Login runs in a Playwright page inside the `on_browser_created` hook, then `context.storage_state(path=...)`.** This is the documented Crawl4AI pattern. Success = indicator selector/text present after submit.
5. **Logged-in check is a function of the page, not the HTTP code.** HN: `logout` link present. Economist: absence of paywall marker plus article body present. Expiry = indicator missing or URL redirected to login.
6. **Re-login at most once per fetch.** Prevents loops and account lockouts.
7. **Blocked detection by marker:** status 403, `cf-mitigated`, or Cloudflare challenge text in HTML. Surface as distinct outcome.
8. **Economist strategy ladder, stop at first that works:** (a) headless + `storage_state`; (b) Crawl4AI stealth/`magic`, realistic UA, persistent profile; (c) manual headed login once, reuse state; (d) managed browser attached to the user's real Chrome profile. Document which rung passed.
9. **Markdown from Crawl4AI's own generator;** apply a content filter (pruning) to drop nav and boilerplate.

## Risks / Trade-offs

- Cloudflare blocks headless Chromium → ladder in decision 8; "blocked" is an accepted spike result.
- ToS / robots.txt on Economist → personal use accepted by user; no bulk, no redistribution.
- `storage_state` is equivalent to a password → mode `600`, git-ignored, never logged.
- Repeated logins from automation can trigger account flags → one re-login max, prefer manual-login fallback for Economist.
- Site markup changes break selectors/indicators → config is per-site and small; fail loudly.

## Open Questions

- Keyring vs `.env` if the tool graduates past the spike.
- Whether to wrap as MCP server afterwards (separate change).
