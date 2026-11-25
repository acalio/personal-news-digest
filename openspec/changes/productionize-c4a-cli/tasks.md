# Tasks

## 1. Baseline commit

- [x] 1.1 Commit the current spike unchanged as the first commit (excluding `.env`, caches); verify with `git log --oneline` showing one commit and `git status` clean except new files

## 2. uv project setup

- [x] 2.1 Create `pyproject.toml` (hatchling, `requires-python >=3.12,<3.14`, deps `crawl4ai==0.9.6`, `typer`, `python-dotenv`, dev group `pytest`, `[project.scripts] c4a = "c4a.cli:app"`) and `.python-version` (3.12); verify `uv sync` succeeds and creates `uv.lock`
- [x] 2.2 Update `.gitignore` for `.venv/`, `.pytest_cache/`; verify `git status` ignores them

## 3. Package and site configuration

- [x] 3.1 Create `src/c4a/sites.py` (dataclass, TOML loader, default + `~/.c4a/sites.toml` override, `ConfigError`) and the shipped `sites.toml` with `hn` and `economist`; verify with `tests/test_sites.py` (valid file, missing field names site+field, override precedence)
- [x] 3.2 Create `src/c4a/core.py` by moving `login`, `_get`, `classify`, `fetch` from `c4a.py` with an `Outcome` enum, exceptions instead of `sys.exit`, and no import-time side effects; verify `tests/test_classify.py` (moved from `test_c4a.py`) passes and `import c4a.core` creates no `~/.c4a` directory

## 4. Typer CLI

- [x] 4.1 Create `src/c4a/cli.py` with `login <site> [--manual] [--warm URL]` and `fetch <url>`, mapping exceptions to one-line stderr messages and exit 1; verify `tests/test_cli.py` with `CliRunner` covers `--help`, unknown site, and missing env vars (no traceback, exit 1)
- [x] 4.2 Delete `c4a.py` and root `test_c4a.py`; verify `uv run pytest` passes and `uv run c4a --help` lists both commands

## 5. Docs and end-to-end check

- [x] 5.1 Add README with install (`uv sync`, `uv run playwright install chromium`), `.env` setup, usage, `sites.toml` override, and update `FINDINGS.md` command examples to `uv run c4a ...`; verify the documented commands run as written
- [x] 5.2 Integration check: `uv run c4a login hn` then `uv run c4a fetch https://news.ycombinator.com/` returns `[ok]` and markdown, matching the spike's behavior
- [ ] 5.3 Commit the refactor as the second commit; verify `git log --oneline` shows two commits and `.env` is not tracked

## Workflow follow-up

- Archive the change after review, which syncs `cli-interface` and `site-configuration` into the main specs.
