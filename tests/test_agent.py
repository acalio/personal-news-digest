import asyncio, json
from types import SimpleNamespace as NS
import pytest
from c4a import agent
from c4a.sites import ConfigError, load_sites

PW = "s3cret-pw"


class Page:
    def __init__(self):
        self.filled = []

    async def evaluate(self, js):
        return {"url": "x", "elements": []}

    def locator(self, sel):
        page = self

        class L:
            first = None

            async def fill(self, text, timeout=0):
                page.filled.append(text)

            async def click(self, timeout=0):
                pass

        l = L(); l.first = l
        return l

    async def wait_for_timeout(self, ms):
        pass


def client(*calls):
    """Fake LLM: each create() returns the next tool call, then keeps sending a click."""
    seq = iter(calls)
    sent = []

    async def create(model, messages, **kw):
        sent.append(json.dumps(messages))
        name, args = next(seq, ("click", {"i": 0}))
        tc = NS(id="1", function=NS(name=name, arguments=json.dumps(args)))
        m = NS(tool_calls=[tc], model_dump=lambda exclude_none=True: {"role": "assistant", "tool_calls": [
            {"id": "1", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]})
        return NS(choices=[NS(message=m)])

    return NS(chat=NS(completions=NS(create=create)), sent=sent)


def run(c, logged_in, page=None):
    page = page or Page()
    return asyncio.run(agent.run(page, "k", "m", "me", PW, logged_in, client=c)), page


def test_missing_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(ConfigError, match="OPENROUTER_API_KEY"):
        agent.config()


def test_default_model(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    monkeypatch.delenv("C4A_AGENT_MODEL", raising=False)
    assert agent.config()[1] == "google/gemini-2.5-flash"


def test_placeholders_substituted_and_password_never_sent():
    c = client(("fill", {"i": 1, "text": "{pass}"}), ("done", {}))
    state = {"n": 0}

    async def li():
        state["n"] += 1
        return state["n"] > 2  # logged in only after the fill step

    ok, page = run(c, li)
    assert ok and page.filled == [PW]
    assert not any(PW in m for m in c.sent)


def test_step_cap_and_indicator_decides():
    c = client()  # never done, never logged in

    async def never():
        return False

    ok, _ = run(c, never)
    assert not ok and len(c.sent) == agent.MAX_STEPS


def test_done_without_indicator_fails():
    async def never():
        return False

    ok, _ = run(client(("done", {})), never)
    assert not ok


def test_site_without_selectors_parses(tmp_path):
    f = tmp_path / "s.toml"
    f.write_text('[x]\nhost="x.com"\nlogin_url="https://x.com/l"\nenv=["A","B"]\n')
    assert load_sites(f)["x"].user_sel == ""
