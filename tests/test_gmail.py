import json
import subprocess

import pytest

from c4a import gmail
from c4a.sites import ConfigError

SEARCH = {"count": 1, "threads": [{
    "id": "t1", "date": "2026-11-27 09:02",
    "from": "A <a@x>", "subject": "Hello",
}]}
GET = {"message": {"id": "t1", "body": "Body text"}}

OK = subprocess.CompletedProcess


@pytest.fixture(autouse=True)
def _gog_present(monkeypatch):
    monkeypatch.setattr(gmail.shutil, "which", lambda _: "/usr/bin/gog")


def _fake(cmd, capture_output=False, text=False, env=None):
    if cmd[0] == "pass":
        return OK(cmd, 0, "keyring-secret\n", "")
    if cmd[2] == "search":
        return OK(cmd, 0, json.dumps(SEARCH), "")
    return OK(cmd, 0, json.dumps(GET), "")


def test_fetch_unread_formats(monkeypatch):
    monkeypatch.setenv("GOG_KEYRING_PASSWORD", "x")
    monkeypatch.setattr(gmail.subprocess, "run", _fake)
    md = gmail.fetch_unread(1)
    assert "# Hello" in md
    assert "**From:** A <a@x>" in md
    assert "**Date:** 2026-11-27 09:02" in md
    assert "Body text" in md
    assert md.rstrip().endswith("---")


def test_empty_inbox(monkeypatch):
    monkeypatch.setenv("GOG_KEYRING_PASSWORD", "x")
    monkeypatch.setattr(gmail.subprocess, "run", lambda c, **k: OK(c, 0, json.dumps({"threads": []}), ""))
    assert gmail.fetch_unread(5) == ""


def test_keyring_from_pass(monkeypatch):
    monkeypatch.delenv("GOG_KEYRING_PASSWORD", raising=False)
    seen = {}

    def run(cmd, capture_output=False, text=False, env=None):
        if cmd[0] == "pass":
            return OK(cmd, 0, "keyring-secret\n", "")
        seen["env"] = env
        return OK(cmd, 0, json.dumps({"threads": []}), "")

    monkeypatch.setattr(gmail.subprocess, "run", run)
    gmail.fetch_unread(1)
    assert seen["env"]["GOG_KEYRING_PASSWORD"] == "keyring-secret"


def test_pass_missing(monkeypatch):
    monkeypatch.delenv("GOG_KEYRING_PASSWORD", raising=False)

    def run(cmd, **k):
        raise FileNotFoundError

    monkeypatch.setattr(gmail.subprocess, "run", run)
    with pytest.raises(ConfigError):
        gmail.fetch_unread(1)


def test_pass_entry_missing(monkeypatch):
    monkeypatch.delenv("GOG_KEYRING_PASSWORD", raising=False)
    monkeypatch.setattr(gmail.subprocess, "run", lambda c, **k: OK(c, 1, "", "no entry"))
    with pytest.raises(ConfigError):
        gmail.fetch_unread(1)


def test_gog_missing(monkeypatch):
    monkeypatch.setenv("GOG_KEYRING_PASSWORD", "x")
    monkeypatch.setattr(gmail.shutil, "which", lambda _: None)
    with pytest.raises(ConfigError):
        gmail.fetch_unread(1)


def test_gog_error(monkeypatch):
    monkeypatch.setenv("GOG_KEYRING_PASSWORD", "x")
    monkeypatch.setattr(gmail.subprocess, "run", lambda c, **k: OK(c, 1, "", "boom"))
    with pytest.raises(ConfigError):
        gmail.fetch_unread(1)


def test_fetch_messages_watermark_account_and_skip(monkeypatch):
    monkeypatch.setenv("GOG_KEYRING_PASSWORD", "x")
    cmds = []
    threads = {"threads": [
        {"id": "seen1", "date": "2026-11-27", "from": "A", "subject": "Old"},
        {"id": "new2", "date": "2026-11-28", "from": "B", "subject": "New"},
    ]}

    def run(cmd, **k):
        cmds.append(cmd)
        if cmd[2] == "search":
            return OK(cmd, 0, json.dumps(threads), "")
        return OK(cmd, 0, json.dumps({"message": {"id": cmd[3], "body": "Fresh body"}}), "")

    monkeypatch.setattr(gmail.subprocess, "run", run)
    msgs = gmail.fetch_messages("is:unread in:inbox", after_ts=1700000000, max_items=5, account="me@x.com", skip_ids={"gmail:seen1"})
    assert len(msgs) == 1 and msgs[0]["id"] == "new2" and "Fresh body" in msgs[0]["markdown"]
    assert "after:1700000000" in cmds[0][3]
    assert "--account" in cmds[0] and "me@x.com" in cmds[0]
    assert "--sanitize-content" not in cmds[1]
    assert len(cmds) == 2  # search + only 1 get (seen1 skipped)


def test_fetch_messages_preserves_links_from_html_payload_and_body(monkeypatch):
    import base64

    monkeypatch.setenv("GOG_KEYRING_PASSWORD", "x")
    html_part = base64.urlsafe_b64encode(
        b'<p>Leggi <a href="https://example.com/art1">questo articolo</a> o https://example.com/raw</p>'
    ).decode("ascii").rstrip("=")
    threads = {"threads": [
        {"id": "t_mime", "date": "2026-11-28", "from": "A", "subject": "MIME HTML"},
        {"id": "t_body", "date": "2026-11-28", "from": "B", "subject": "Body HTML"},
    ]}
    gets = {
        "t_mime": {"message": {
            "id": "t_mime",
            "payload": {
                "mimeType": "multipart/alternative",
                "parts": [
                    {"mimeType": "text/plain", "body": {"data": ""}},
                    {"mimeType": "text/html", "body": {"data": html_part}},
                ],
            },
        }},
        "t_body": {"message": {
            "id": "t_body",
            "body": '<div>Vai a <a href="https://example.org/news">News</a></div>',
        }},
    }

    def run(cmd, **k):
        if cmd[2] == "search":
            return OK(cmd, 0, json.dumps(threads), "")
        assert "--sanitize-content" not in cmd
        return OK(cmd, 0, json.dumps(gets[cmd[3]]), "")

    monkeypatch.setattr(gmail.subprocess, "run", run)
    msgs = gmail.fetch_messages()
    assert "[questo articolo](https://example.com/art1)" in msgs[0]["markdown"]
    assert "https://example.com/raw" in msgs[0]["markdown"]
    assert "[News](https://example.org/news)" in msgs[1]["markdown"]

