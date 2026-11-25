# Proposal

## Why

The Crawl4AI auth spike works (see archived `crawl4ai-auth-spike`) but lives in a single script, `c4a.py`. Dependencies are not recorded, site definitions are hardcoded, the library code calls `sys.exit` and creates directories at import time, and the CLI is a hand-parsed `sys.argv`. This blocks reuse (for example a future MCP wrapper) and reproducible installs.

## What Changes

- Manage the project with `uv`: `pyproject.toml`, `uv.lock`, `.python-version` (3.12), `requires-python >=3.12,<3.14` (Crawl4AI 0.9.6 does not support 3.14).
- Turn `c4a.py` into an installable `c4a` package under `src/c4a/` with a console script entry point.
- Replace manual `sys.argv` parsing with a Typer CLI: `c4a login <site> [--manual] [--warm URL]` and `c4a fetch <url>`.
- Move per-site definitions from the hardcoded `SITES` dict to `sites.toml`.
- Remove import-time side effects and `sys.exit` from library code; errors are raised in the core and turned into exit codes only in the CLI.
- Move tests to `tests/`; keep the existing `classify` tests passing.
- Make the first git commit the spike as-is, then the refactor as a second commit, so history shows the transition.
- **BREAKING (CLI only)**: `--warm` becomes a named option; the old form (a bare URL after `--manual`) is no longer accepted. Command names, exit codes (0 or 1), outputs, and the stderr/stdout split stay the same.

Out of scope: structured logging, a richer exit-code contract, `setup`/`logout`/`sites` commands, keyring secrets (credentials stay in `.env`), MCP wrapper, CI.

## Capabilities

### New Capabilities
- `cli-interface`: the `c4a` command line, with its commands, options, help, exit codes, and output streams.
- `site-configuration`: how supported sites are declared in `sites.toml` (selectors, login URL, logged-in proof, env var names), where that file is found, and what happens when it is invalid.

### Modified Capabilities

None. `site-login-session` and `authenticated-page-extraction` keep their current requirements; the behavior they describe does not change.

## Impact

- Code: `c4a.py` and `test_c4a.py` are replaced by `src/c4a/` and `tests/`.
- New files: `pyproject.toml`, `uv.lock`, `.python-version`, `sites.toml`, README snippet on install and `playwright install chromium`.
- Dependencies: `crawl4ai==0.9.6` (pinned minor), `typer`, `python-dotenv`; dev: `pytest`.
- Users: invocation changes from `python c4a.py ...` to `uv run c4a ...`.
