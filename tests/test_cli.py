from typer.testing import CliRunner
from c4a.cli import app

run = CliRunner().invoke


def test_help():
    assert "login" in run(app, ["--help"]).output and "--warm" in run(app, ["login", "--help"]).output


def test_unknown_site():
    r = run(app, ["login", "nosuch"])
    assert r.exit_code == 1 and "hn" in r.output and "Traceback" not in r.output


def test_missing_env(monkeypatch):
    for v in ("HN_USER", "HN_PASS"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setattr("c4a.cli.load_dotenv", lambda: None)
    r = run(app, ["login", "hn"])
    assert r.exit_code == 1 and "missing env vars: HN_USER, HN_PASS" in r.output and r.exception.__class__ is SystemExit


def test_sync_help_and_errors(monkeypatch, tmp_path):
    assert "--source" in run(app, ["sync", "--help"]).output
    r = run(app, ["sync", "--source", "nosuch"])
    assert r.exit_code == 1 and "unknown source 'nosuch'" in r.output and "Traceback" not in r.output

    async def fake_sync(only_sources=(), extra_urls=()):
        p = tmp_path / "doc.md"
        p.write_text("# ok")
        return [p]

    monkeypatch.setattr("c4a.cli._sync", fake_sync)
    r2 = run(app, ["sync"])
    assert r2.exit_code == 0 and "doc.md" in r2.output and "[sync: 1 saved]" in r2.output


def test_classify_help_and_cli(monkeypatch):
    assert "--reclassify" in run(app, ["classify", "--help"]).output
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr("c4a.cli.load_dotenv", lambda: None)
    r = run(app, ["classify"])
    assert r.exit_code == 1 and "missing env vars: OPENROUTER_API_KEY" in r.output and "Traceback" not in r.output

    async def fake_classify(only_sources=(), reclassify=False, model=None):
        return [{"key": "k1"}], "## By Priority\n### HIGH (1)"

    monkeypatch.setattr("c4a.cli._classify", fake_classify)
    r2 = run(app, ["classify", "--source", "inbox", "--reclassify", "--model", "x/y"])
    assert r2.exit_code == 0 and "## By Priority" in r2.output and "[classify: 1 classified]" in r2.output
