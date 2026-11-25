# Design

## Context

Single file `c4a.py` (161 lines) plus `test_c4a.py` (6 tests on `classify`). Problems and motivation: see proposal.md. Gotchas learned in the spike that the refactor must preserve (they are non-obvious):
- Crawl4AI 0.9.6 ignores `AsyncWebCrawler(hooks=...)`; use `crawler_strategy.set_hook`.
- With `use_persistent_context`, `on_browser_created` gets `browser=None`; use the `context` kwarg.
- The login must wipe the persistent profile first.
- State files live in `~/.c4a` (WSL ext4), because `chmod 600` is a no-op on `/mnt/c`.
- Crawl4AI 0.9.6 supports Python 3.10 to 3.13 only.

## Goals / Non-Goals

**Goals:**
- Reproducible install and run with `uv sync` / `uv run c4a`.
- Library code that can be imported without side effects and without killing the process.
- Behavior identical to the spike except the `--warm` option form.

**Non-Goals:**
- Logging framework, exit-code taxonomy, extra commands, keyring, CI, MCP server.
- Rewriting the login algorithm: it is moved, not redesigned.

## Decisions

1. **`src/c4a/` package, three modules: `cli.py`, `core.py`, `sites.py`.** `cli` is Typer only, `core` has login/fetch/classify, `sites` has the dataclass and TOML loader. Alternative: a module per concern (auth, fetch, config...); rejected, 160 lines do not justify five files. Alternative: keep a flat module; rejected, the console-script entry point and later MCP reuse want a package.
2. **Entry point via `[project.scripts] c4a = "c4a.cli:app"`, build backend `hatchling`** (uv's default for packaged projects).
3. **Errors as exceptions in core, exit codes at the edge.** `core` raises `MissingCredentials`, `UnknownSite`, `ConfigError` (a small shared base). `cli` catches them, prints the one-line message to stderr, and raises `typer.Exit(1)`. Replaces `sys.exit` in `creds()`.
4. **No import-time side effects.** `STATE_DIR` creation (`mkdir 0o700`) and `load_dotenv()` move into a function called from the CLI callback and from core entry points as needed. Keeps tests and an MCP wrapper clean.
5. **Outcomes become an `Enum(str)`** with the same string values (`ok`, `blocked`, `logged_out_or_paywalled`, `empty`, `failed`, `login_failed`), so printed labels do not change and `classify` tests only need the import path updated.
6. **`sites.toml` format:** one table per site, keys mirror the old dict. `ok_cookie`, `ok`, `paywall`, `drop` optional; `env = ["HN_USER", "HN_PASS"]` as a list.
   ```toml
   [hn]
   host = "news.ycombinator.com"
   login_url = "https://news.ycombinator.com/login"
   user_sel = "input[name=acct]"
   pass_sel = "input[name=pw]"
   submit_sel = "input[type=submit]"
   ok = ">logout<"
   env = ["HN_USER", "HN_PASS"]
   drop = ".pagetop, .yclinks"
   ```
   Parsed with stdlib `tomllib` (3.11+). Loaded into a frozen dataclass; missing required fields raise `ConfigError` naming site and field. Alternative: YAML or pydantic; rejected (extra dependency for ~6 fields).
7. **Config lookup (assumption, not confirmed by the user):** default `sites.toml` shipped inside the package (as package data), overridden per site by `~/.c4a/sites.toml` when present. Alternative: repo-root file only; rejected because it breaks for an installed tool.
8. **Dependencies:** `crawl4ai==0.9.6`, `typer`, `python-dotenv` (declared explicitly), dev group `pytest`. `playwright install chromium` stays a documented manual step in the README (a `setup` command is out of scope).
9. **Tests:** move `test_c4a.py` to `tests/test_classify.py`; add loader tests (valid TOML, missing field, override precedence) and a Typer `CliRunner` test for help, unknown site, and missing env vars. No browser tests.
10. **Git history:** first commit contains the spike as-is (tagged in the message), the second contains the refactor.

## Risks / Trade-offs

- [Behavior drift while moving login code] → Move verbatim, change only references (`SITES[site]` to a `Site` object); keep the existing `ponytail:` comments that record spike gotchas.
- [`--warm` breaking change] → Acceptable: single user; documented in README.
- [Package-data default `sites.toml` not found when installed] → Use `importlib.resources`; covered by a loader test.
- [Pinned `crawl4ai==0.9.6` stops getting fixes] → Intentional for now since `set_hook` workaround is version specific; revisit when upgrading.
