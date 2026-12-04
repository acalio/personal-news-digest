import asyncio, json
from types import SimpleNamespace
import pytest
from c4a import classify
from c4a.sites import ConfigError
from c4a.store import load_classifications, save_doc


def _fake_client(responses: dict[str, dict]):
    calls = []

    async def post(url, *, body, cast_to=dict):
        state = body["state"]
        calls.append((url, body["model"], state, body["questions"]))
        for k, v in responses.items():
            if k in state:
                return v
        return {"answers": {"topic": {"type": "choice", "choice": "gen_ai"}, "reading_type": {"type": "choice", "choice": "brief"}, "priority": {"type": "choice", "choice": "high"}}}

    return SimpleNamespace(post=post), calls


def test_load_classify_config_and_clean_text(tmp_path):
    cfg = classify.load_classify_config(tmp_path / "none.toml")
    assert cfg.model == "typesafe/jev-1.14" and cfg.concurrency == 8 and cfg.max_chars == 3500
    f = tmp_path / "sources.toml"
    f.write_text('[classify]\nmodel = "custom/m"\nmax_chars = 100\n')
    cfg2 = classify.load_classify_config(f)
    assert cfg2.model == "custom/m" and cfg2.max_chars == 100
    cfg3 = classify.load_classify_config(f, model="cli/m")
    assert cfg3.model == "cli/m"

    dirty = "Read [this article](https://link.mail.beehiiv.com/ss/c/very-long-tracking-url) at https://raw.url/x\u200c now!   " + "a" * 200
    cleaned = classify.clean_text(dirty, max_chars=50)
    assert "beehiiv" not in cleaned and "raw.url" not in cleaned
    assert cleaned.startswith("Read this article at now!") and len(cleaned) <= 50


def test_parse_classification_and_fallbacks():
    dec = {
        "model": "typesafe/jev-1.14-20261014",
        "answers": {
            "topic": {"type": "choice", "choice": "gen_ai", "confidence": 0.99},
            "reading_type": {"type": "choice", "choice": "roundup", "confidence": 0.95},
            "priority": {"type": "choice", "choice": "high", "confidence": 0.91},
        },
    }
    assert classify.parse_classification(dec) == {"topic": "gen_ai", "reading_type": "roundup", "priority": "high", "tags": [], "summary": ""}

    fenced = '```json\n{"topic":"gen_ai","reading_type":"roundup","priority":"high","tags":["Python","MCP"],"summary":"Good newsletter."}\n```'
    p = classify.parse_classification(fenced)
    assert p == {"topic": "gen_ai", "reading_type": "roundup", "priority": "high", "tags": ["python", "mcp"], "summary": "Good newsletter."}

    bad_enum = '{"topic":"unknown","reading_type":"weird","priority":"urgent"}'
    p2 = classify.parse_classification(bad_enum)
    assert p2["topic"] == "culture_misc" and p2["reading_type"] == "brief" and p2["priority"] == "low"


def test_classify_all_incremental_and_reclassify(tmp_path, monkeypatch):
    save_doc("inbox", "gmail:1", "Import AI 483", "# Import AI\n[Link](https://track.me/123) about LLMs", root=tmp_path)
    save_doc("hn", "url:https://x.com/2", "Black Friday 40% Off", "Promo discount", root=tmp_path)

    client, calls = _fake_client({
        "Import AI 483": {"answers": {"topic": {"type": "choice", "choice": "gen_ai"}, "reading_type": {"type": "choice", "choice": "roundup"}, "priority": {"type": "choice", "choice": "high"}}},
        "Black Friday": {"answers": {"topic": {"type": "choice", "choice": "noise"}, "reading_type": {"type": "choice", "choice": "skip"}, "priority": {"type": "choice", "choice": "skip"}}},
    })

    new_rows, report = asyncio.run(classify.classify_all(root=tmp_path, user_file=tmp_path / "none.toml", client=client))
    assert len(new_rows) == 2 and len(calls) == 2
    assert calls[0][0] == "https://openrouter.ai/api/alpha/decisions"
    assert "track.me" not in calls[0][2]
    assert set(calls[0][3]) >= {"topic", "reading_type", "priority"}
    assert "### HIGH (1)" in report and "### gen_ai (1)" in report and "Import AI 483" in report

    # Second run is incremental: 0 new LLM calls
    new_rows2, _ = asyncio.run(classify.classify_all(root=tmp_path, user_file=tmp_path / "none.toml", client=client))
    assert len(new_rows2) == 0 and len(calls) == 2

    # Reclassify filtered by source=inbox
    new_rows3, report3 = asyncio.run(classify.classify_all(only_sources=("inbox",), reclassify=True, model="override/m", root=tmp_path, user_file=tmp_path / "none.toml", client=client))
    assert len(new_rows3) == 1 and len(calls) == 3 and calls[-1][1] == "override/m"
    assert "Import AI 483" in report3 and "Black Friday" not in report3
    stored = load_classifications(tmp_path)
    assert len(stored) == 2 and stored["gmail:1"]["model"] == "override/m"


def test_classify_missing_api_key(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(ConfigError, match="missing env vars: OPENROUTER_API_KEY"):
        asyncio.run(classify.classify_all(root=tmp_path, user_file=tmp_path / "none.toml"))
