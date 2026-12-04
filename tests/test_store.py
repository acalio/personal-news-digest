from c4a.store import (
    get_watermark,
    load_classifications,
    load_ledger,
    load_ledger_entries,
    normalize_url,
    save_classifications,
    save_doc,
    set_watermark,
)


def test_normalize_url():
    u = "HTTPS://Example.COM/a/b?utm_source=x&keep=1&fbclid=2&gclid=3#sec"
    assert normalize_url(u) == "https://example.com/a/b?keep=1"
    assert normalize_url("https://example.com") == "https://example.com/"


def test_watermark_roundtrip(tmp_path):
    assert get_watermark("inbox", tmp_path) is None
    set_watermark("inbox", 1700000000, tmp_path)
    assert get_watermark("inbox", tmp_path) == 1700000000


def test_save_doc_and_ledger_dedupe(tmp_path):
    seen = load_ledger(tmp_path)
    p1 = save_doc("hn", "url:https://example.com/1", "Hello World!", "# Hello\nbody", root=tmp_path, ledger=seen)
    assert p1 and p1.exists() and "hello-world" in p1.name
    assert "url:https://example.com/1" in load_ledger(tmp_path)
    entries = load_ledger_entries(tmp_path)
    assert len(entries) == 1 and entries[0]["title"] == "Hello World!"
    assert save_doc("hn", "url:https://example.com/1", "Hello World!", "# Hello\nbody", root=tmp_path, ledger=seen) is None
    assert save_doc("hn", "url:https://example.com/1", "Hello World!", "# Hello\nbody", root=tmp_path) is None


def test_classifications_roundtrip_and_dedupe(tmp_path):
    assert load_classifications(tmp_path) == {}
    save_classifications([{"key": "k1", "topic": "gen_ai", "priority": "high"}, {"key": "k2", "topic": "noise", "priority": "skip"}], tmp_path)
    save_classifications([{"key": "k1", "topic": "software_eng", "priority": "medium"}], tmp_path)
    out = load_classifications(tmp_path)
    assert len(out) == 2 and out["k1"]["topic"] == "software_eng"
    assert len((tmp_path / "classifications.jsonl").read_text().splitlines()) == 2
