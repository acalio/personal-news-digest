import asyncio
import pytest
from c4a import core, gmail, sources
from c4a.sites import ConfigError, load_sites
from c4a.store import load_ledger

SITES = load_sites("/nonexistent")


def test_load_defaults_and_override(tmp_path):
    s = sources.load_sources(tmp_path / "none.toml")
    assert {"hn", "economist", "inbox"} <= s.keys() and "classify" not in s
    f = tmp_path / "sources.toml"
    f.write_text('[inbox]\ntype="gmail"\nquery="from:boss"\n[blog]\ntype="rss"\nurl="https://x.com/feed.xml"\n[classify]\nmodel="x/y"\n')
    s2 = sources.load_sources(f)
    assert s2["inbox"].query == "from:boss" and "blog" in s2 and "hn" in s2 and "classify" not in s2


def test_unknown_type_and_missing_required(tmp_path):
    f = tmp_path / "bad.toml"
    f.write_text('[x]\ntype="tiktok"\n')
    with pytest.raises(ConfigError, match="unknown type 'tiktok'"):
        sources.load_sources(f)
    f.write_text('[w]\ntype="web"\n')
    with pytest.raises(ConfigError, match="missing url"):
        sources.load_sources(f)


def test_register_custom_source_type(tmp_path):
    @sources.register_source("custom_api", required=("endpoint",))
    async def _run_custom(src, **kw):
        return [tmp_path / src.extra["endpoint"]]

    try:
        f = tmp_path / "s.toml"
        f.write_text('[myapi]\ntype="custom_api"\nendpoint="https://api.example.com/v1"\n')
        loaded = sources.load_sources(f)
        assert loaded["myapi"].extra["endpoint"] == "https://api.example.com/v1"
    finally:
        sources.SOURCES.pop("custom_api", None)


def test_gmail_handler(monkeypatch, tmp_path):
    seen_args = {}

    def fake_fetch_messages(query, after_ts=None, max_items=10, account=None, skip_ids=()):
        seen_args["after_ts"] = after_ts
        return [{"id": "m1", "subject": "Subj 1", "sender": "a@b", "date": "2026-11-30", "markdown": "# Subj 1\nbody"}]

    monkeypatch.setattr(gmail, "fetch_messages", fake_fetch_messages)
    src = sources.Source(name="inbox", type="gmail", query="is:unread")
    ledger = load_ledger(tmp_path)
    _, fn = sources.SOURCES["gmail"]
    saved = asyncio.run(fn(src, watermark=1700000000, ledger=ledger, sites=SITES, root=tmp_path))
    assert len(saved) == 1 and saved[0].exists()
    assert seen_args["after_ts"] == 1700000000
    assert "gmail:m1" in ledger


def test_web_handler_filters_links_and_dedupes(monkeypatch, tmp_path):
    html = """
    <html><body>
      <a href="/art/1?utm_source=x">Article One</a>
      <a href="/art/2">Article Two</a>
      <a href="/about">About</a>
    </body></html>
    """
    async def fake_fetch_html(url, sites, log=None):
        return core.Outcome.OK, html

    async def fake_fetch_many(urls, sites, concurrency=4, log=None):
        return {u: (core.Outcome.OK, f"# Content for {u}\n" + "word " * 30) for u in urls}

    monkeypatch.setattr(core, "fetch_html", fake_fetch_html)
    monkeypatch.setattr(core, "fetch_many", fake_fetch_many)
    src = sources.Source(name="mysite", type="web", url="https://example.com/index", link_pattern=r"/art/\d+")
    ledger = {"url:https://example.com/art/1"}
    _, fn = sources.SOURCES["web"]
    saved = asyncio.run(fn(src, watermark=None, ledger=ledger, sites=SITES, root=tmp_path, log=lambda _: None))
    assert len(saved) == 1 and "article-two" in saved[0].name
    assert "url:https://example.com/art/2" in ledger


def test_rss_handler_rss_and_atom(monkeypatch, tmp_path):
    rss_xml = """<?xml version="1.0"?>
    <rss version="2.0"><channel>
      <item><title>Old Post</title><link>https://blog.com/old</link><pubDate>Mon, 01 Jan 2024 00:00:00 +0000</pubDate></item>
      <item><title>New Post</title><link>https://blog.com/new</link><pubDate>Mon, 30 Nov 2026 12:00:00 +0000</pubDate></item>
    </channel></rss>"""
    atom_xml = """<?xml version="1.0"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry><title>Atom Entry</title><link href="https://blog.com/atom"/><updated>2026-11-30T12:00:00Z</updated></entry>
    </feed>"""
    assert sources.parse_feed(atom_xml) == [("https://blog.com/atom", "Atom Entry")]

    monkeypatch.setattr(sources, "_fetch_feed_xml", lambda u: rss_xml)
    async def fake_fetch_many(urls, sites, concurrency=4, log=None):
        return {u: (core.Outcome.OK, "# Post\n" + "word " * 30) for u in urls}
    monkeypatch.setattr(core, "fetch_many", fake_fetch_many)

    src = sources.Source(name="feed", type="rss", url="https://blog.com/rss")
    ledger = set()
    _, fn = sources.SOURCES["rss"]
    saved = asyncio.run(fn(src, watermark=1735689600, ledger=ledger, sites=SITES, root=tmp_path, log=lambda _: None))
    assert len(saved) == 1 and "new-post" in saved[0].name
    assert "url:https://blog.com/new" in ledger and "url:https://blog.com/old" not in ledger
