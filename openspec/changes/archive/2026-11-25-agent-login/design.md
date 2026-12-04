## Context

Login today: `core.login` fills `user_sel`/`pass_sel`/`submit_sel` inside the `on_browser_created` hook on a persistent context. Economist login works; DataDome blocks the later fetch and needs a human (`--manual --warm`). An LLM cannot fix DataDome (fingerprint, IP, behavior signals), so scope is the login form only.

## Goals / Non-Goals

**Goals:** selector-free login; tolerate flow changes; passwords never reach the LLM; deterministic success check.
**Non-Goals:** DataDome/captcha solving; replacing `--manual --warm`; agentic fetching.

## Decisions

- **LLM via OpenRouter** (OpenAI-compatible, `base_url=https://openrouter.ai/api/v1`), model `google/gemini-2.5-flash`, override `C4A_AGENT_MODEL`. Key from process env, not `.env`.
- **Agent runs in the same persistent context** inside the existing hook, then `storage_state` saved as now. Fetch path untouched.
- **Credential placeholders:** agent sees `{user}`/`{pass}` tokens; harness substitutes at `fill`. With browser-use, `sensitive_data`. With a hand-rolled loop, the `type` tool takes a placeholder name.
- **Deterministic success:** reuse `ok`/`ok_cookie` poll; agent `done` is advisory only.
- **Bounds:** ~15 steps and a timeout.
- **Flow:** scripted first; on failure or missing selectors, agent. `--agent` forces the agent.
- **Library choice via spike:** try `browser-use`; if it conflicts with `crawl4ai==0.9.6` / Playwright, hand-roll a screenshot -> tool-call loop on the `openai` SDK (~60 lines).
- `sites.toml`: `user_sel`/`pass_sel`/`submit_sel` become optional.

## Risks / Trade-offs

- Dependency conflict (browser-use vs crawl4ai) -> spike first, hand-rolled fallback.
- Login page screenshots/DOM go to third-party providers via OpenRouter -> acceptable for login pages; document it.
- Screenshots could show typed values -> placeholders substituted without rendering the password; verify on a real run.
- LLM nondeterminism -> step cap, deterministic success check, scripted path stays default.
- Does not remove the Economist DataDome manual step.
