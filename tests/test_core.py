import asyncio
from types import SimpleNamespace as N
from c4a import core
from c4a.sites import load_sites

SITES = load_sites("/nonexistent")


def _res(html=">logout<", md="word " * 40, status=200, ok=True):
    return N(html=html, status_code=status, success=ok, error_message="err", markdown=N(fit_markdown=md, raw_markdown=md))


def test_fetch_many_groups_by_site_and_retries_once(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "STATE_DIR", tmp_path)
    (tmp_path / "hn_state.json").write_text("{}")
    calls, logins = [], []

    async def fake_get_many(urls, site, sem):
        calls.append((site.name if site else None, list(urls)))
        if len(calls) == 1 and site and site.name == "hn":
            return {u: _res(html="<a>login</a>") for u in urls}  # expired on first try
        return {u: _res() for u in urls}

    async def fake_login(site):
        logins.append(site.name)
        return True

    monkeypatch.setattr(core, "_get_many", fake_get_many)
    monkeypatch.setattr(core, "login", fake_login)
    urls = ["https://news.ycombinator.com/item?id=1", "https://news.ycombinator.com/item?id=2", "https://example.org/a"]
    out = asyncio.run(core.fetch_many(urls, SITES, concurrency=2, log=lambda _: None))
    assert all(o == core.Outcome.OK for o, _ in out.values())
    assert logins == ["hn"]
    assert ("hn", ["https://news.ycombinator.com/item?id=1", "https://news.ycombinator.com/item?id=2"]) in calls
    assert (None, ["https://example.org/a"]) in calls


def test_run_cfg_preserves_links_in_fit_markdown():
    gen = core._run_cfg(None).markdown_generator
    html = """
    <article>
      <p>Paragraph with enough words to pass the pruning filter and an <a href="https://example.com/inline">inline link</a> inside the sentence.</p>
      <div><span>Source:</span><a href="https://example.com/standalone">Standalone Link</a></div>
      <ul>
        <li><a href="https://example.com/item1">First item link</a></li>
        <li><a href="https://example.com/item2">Second item link</a></li>
      </ul>
    </article>
    """
    res = gen.generate_markdown(input_html=html)
    assert "[inline link](https://example.com/inline)" in res.fit_markdown
    assert "[Standalone Link](https://example.com/standalone)" in res.fit_markdown
    assert "[First item link](https://example.com/item1)" in res.fit_markdown
    assert "[Second item link](https://example.com/item2)" in res.fit_markdown

