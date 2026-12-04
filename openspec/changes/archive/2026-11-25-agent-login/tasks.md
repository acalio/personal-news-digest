## 1. Spike

- [x] 1.1 Spike: `browser-use` resolves but pulls ~25 deps and its own CDP session; chose hand-rolled loop on `openai` SDK
- [x] 1.2 Confirm the agent can run on the persistent context from the `on_browser_created` hook

## 2. Core

- [x] 2.1 Config: read `OPENROUTER_API_KEY`, `C4A_AGENT_MODEL` (default `google/gemini-2.5-flash`); raise `ConfigError` subclass if key missing, before browser launch
- [x] 2.2 Agent login in `core.py`: placeholder creds, step cap, timeout, deterministic `ok`/`ok_cookie` check, save `storage_state`
- [x] 2.3 Make `user_sel`/`pass_sel`/`submit_sel` optional in `sites.py`
- [x] 2.4 Fallback: scripted login failure or no selectors -> one agent attempt

## 3. CLI

- [x] 3.1 Add `--agent` to `c4a login`; map errors to exit 1 with "login FAILED"

## 4. Tests and verification

- [x] 4.1 Unit tests: missing key, placeholder substitution (password absent from LLM payload), step cap, success only via indicator, sites without selectors
- [x] 4.2 Real run: `c4a login hn --agent`, `c4a login economist --agent` (login ok; fetch still needs `--warm`)
- [x] 4.3 Update AGENTS.md / FINDINGS.md with agent-login notes
