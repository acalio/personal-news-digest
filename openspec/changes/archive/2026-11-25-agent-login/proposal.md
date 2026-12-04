## Why

Scripted login needs hand-written CSS selectors per site (`sites.toml`) and breaks when a login flow changes (cookie banner, extra step). An LLM agent that drives the login page removes the selectors and tolerates flow changes.

## What Changes

- Add an agent login mode: an LLM (OpenRouter, default `google/gemini-2.5-flash`) drives the login page in the same browser context, using credentials from `.env`.
- Credentials reach the LLM only as placeholders; the harness substitutes real values at the browser.
- Success is still decided deterministically by the site's `ok` / `ok_cookie` marker, never by the LLM.
- `c4a login <site> --agent` forces the agent; scripted login falls back to the agent when its selectors fail or the site has none.
- Out of scope: solving DataDome. The Economist `--manual --warm` step stays human.

## Capabilities

### New Capabilities

### Modified Capabilities
- `site-login-session`: add agent-driven login with credential-placeholder handling and bounded steps.
- `cli-interface`: `c4a login` gains `--agent`.

## Impact

- `src/c4a/core.py` (new agent login path), `src/c4a/cli.py` (`--agent`), `src/c4a/sites.py` (selectors become optional).
- New dependency (`browser-use` or `openai`), to be settled by a spike against `crawl4ai==0.9.6`.
- Env: `OPENROUTER_API_KEY` (process env), optional `C4A_AGENT_MODEL`.
- Login-page screenshots/DOM leave the machine to OpenRouter providers.
