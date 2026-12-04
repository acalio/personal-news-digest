import asyncio
import pytest
from c4a import core, gmail, sync
from c4a.sites import ConfigError, load_sites
from c4a.sources import Source
from c4a.store import get_watermark

SITES = load_sites("/nonexistent")


def test_sync_isolates_failure_and_updates_watermark(monkeypatch, tmp_path):
    monkeypatch.setattr(gmail, "fetch_messages", lambda *a, **k: [
        {"id": "t1", "subject": "Mail 1", "sender": "x", "date": "2026-11-30", "markdown": "# Mail 1\nbody"}
    ])

    async def broken_html(url, sites, log=None):
        return core.Outcome.BLOCKED, ""

    async def fake_fetch_many(urls, sites, concurrency=4, log=None):
        return {u: (core.Outcome.OK, "# Manual\n" + "word " * 30) for u in urls}

    monkeypatch.setattr(core, "fetch_html", broken_html)
    monkeypatch.setattr(core, "fetch_many", fake_fetch_many)
    srcs = {
        "bad_web": Source(name="bad_web", type="web", url="https://example.com"),
        "inbox": Source(name="inbox", type="gmail", query="is:unread"),
    }
    errs = []
    saved = asyncio.run(sync.sync_all(sources=srcs, sites=SITES, extra_urls=["https://example.org/m1"], root=tmp_path, log=errs.append))
    assert len(saved) == 2
    assert get_watermark("bad_web", tmp_path) is None
    assert get_watermark("inbox", tmp_path) is not None
    assert any("bad_web" in e for e in errs)


def test_sync_unknown_source(tmp_path):
    with pytest.raises(ConfigError, match="unknown source 'nope'"):
        asyncio.run(sync.sync_all(only_sources=["nope"], sources={"inbox": Source(name="inbox", type="gmail")}, sites=SITES, root=tmp_path))
