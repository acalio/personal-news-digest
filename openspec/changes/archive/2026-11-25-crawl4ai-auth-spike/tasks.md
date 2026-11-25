# Tasks

## 1. Setup

- [x] 1.1 Create Python env with `crawl4ai`, run `crawl4ai-setup`; verify `crawl4ai-doctor` passes in WSL
- [x] 1.2 Add `.gitignore` for `.env`, `*_state.json`, `user_data/`; verify `git check-ignore` matches each
- [x] 1.3 Add `.env.example` with `HN_USER`, `HN_PASS`, `ECONOMIST_USER`, `ECONOMIST_PASS`; verify missing-var run names them

## 2. Hacker News login and session

- [x] 2.1 Implement per-site config (login URL, selectors, logged-in indicator, env var names) with the HN entry; verify config loads
- [x] 2.2 Implement login hook (fill `acct`/`pw`, submit, check `logout` link, save `storage_state` with mode 600); verify state file exists with 600 perms
- [x] 2.3 Implement fetch that reuses saved state; verify second run on a logged-in HN page shows username and submits no login form
- [x] 2.4 Implement expiry detection and single re-login + retry; verify by deleting/corrupting the state file and confirming one re-login then success
- [x] 2.5 (bad-credentials run waived by user to avoid account lockout; login failure path = hook returns False, no state saved) Verify empty-env run fails before launching a browser

## 3. Extraction and failure outcomes

- [x] 3.1 Return main content as markdown with pruning filter; verify HN item page output has no nav boilerplate
- [x] 3.2 Implement outcomes `blocked`, `logged_out_or_paywalled`, `empty`; verify each with a crafted/mock HTML or response fixture in one small test file
- [x] 3.3 Unconfigured site fetches unauthenticated and states so; verify with a public URL

## 4. The Economist feasibility

- [x] 4.1 Add Economist config entry; run rung (a) headless + login hook on one article URL; record outcome and evidence (status, markers)
- [x] 4.2 If blocked, try rung (b) stealth/persistent profile; record outcome
- [x] 4.3 If blocked, implement headed manual-login mode and reuse state (rung c); verify headless fetch with saved state, record outcome
- [x] 4.4 (not needed: rung c succeeded) If still blocked, try rung (d) managed browser on real Chrome profile; record outcome
- [x] 4.5 Write `FINDINGS.md`: which rung worked (or none), evidence, recommendation for graduating to a real tool

## Workflow follow-up

- Decide on keyring vs `.env` and MCP wrapper in a separate change.
- Archive this change after `FINDINGS.md` is reviewed.
