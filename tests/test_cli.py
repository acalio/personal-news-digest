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
