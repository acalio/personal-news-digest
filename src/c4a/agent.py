"""LLM login agent: drives a Playwright page via a DOM digest + tools. Sees placeholders, never real credentials."""
import json, os
from openai import AsyncOpenAI
from .sites import ConfigError

MAX_STEPS = 15  # ponytail: fixed cap, make configurable if a real login needs more

SYSTEM = (
    "You log in to a website. Each turn you get the page URL and its interactive elements (index i). "
    "Use fill(i, text) with the literal placeholders '{user}' and '{pass}' as text (the harness substitutes them), "
    "click(i) to dismiss cookie banners and submit. Call done() when logged in or when you are stuck."
)
TOOLS = [
    {"type": "function", "function": {"name": n, "description": d, "parameters": {
        "type": "object", "properties": p, "required": list(p)}}}
    for n, d, p in [
        ("fill", "Type text into element i", {"i": {"type": "integer"}, "text": {"type": "string"}}),
        ("click", "Click element i", {"i": {"type": "integer"}}),
        ("done", "Finish", {}),
    ]
]
OBSERVE = """() => {
  const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const all = (root, out = []) => {  // pierce open shadow roots (Lightning login forms)
    root.querySelectorAll('input,button,a,select,[role=button]').forEach(e => out.push(e));
    root.querySelectorAll('*').forEach(e => e.shadowRoot && all(e.shadowRoot, out));
    return out;
  };
  const rank = e => (e.tagName === 'A' ? 1 : 0);
  const els = all(document).filter(vis).sort((x, y) => rank(x) - rank(y)).slice(0, 60);
  return {url: location.href, elements: els.map((e, i) => {
    e.setAttribute('data-c4a', i);
    return {i, tag: e.tagName.toLowerCase(), type: e.type, name: e.name, id: e.id,
            placeholder: e.placeholder, text: (e.innerText || e.value || '').slice(0, 60)};
  })};
}"""  # input values are deliberately not exposed


class AgentConfigError(ConfigError):
    pass


def config():
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise AgentConfigError("missing env vars: OPENROUTER_API_KEY")
    return key, os.environ.get("C4A_AGENT_MODEL", "google/gemini-2.5-flash")


async def run(page, key, model, user, pw, logged_in, client=None):
    """Drive the login page until `logged_in()` (deterministic, not the LLM's word) holds or steps run out."""
    client = client or AsyncOpenAI(base_url="https://openrouter.ai/api/v1", api_key=key)
    msgs = [{"role": "system", "content": SYSTEM}]
    for _ in range(MAX_STEPS):
        if await logged_in():
            return True
        msgs.append({"role": "user", "content": json.dumps(await page.evaluate(OBSERVE))})
        m = (await client.chat.completions.create(
            model=model, messages=msgs, tools=TOOLS, tool_choice="required")).choices[0].message
        msgs.append(m.model_dump(exclude_none=True))
        for call in m.tool_calls or []:
            a = json.loads(call.function.arguments or "{}")
            if call.function.name == "done":
                return await logged_in()
            loc = page.locator(f'[data-c4a="{a.get("i")}"]').first
            try:
                if call.function.name == "fill":
                    await loc.fill(a["text"].replace("{user}", user).replace("{pass}", pw), timeout=5000)
                else:
                    await loc.click(timeout=5000)
                res = "ok"
            except Exception as e:
                res = str(e)[:150].replace(pw, "***")
            msgs.append({"role": "tool", "tool_call_id": call.id, "content": res})
            await page.wait_for_timeout(1500)
    return await logged_in()
