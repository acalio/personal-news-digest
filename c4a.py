"""Crawl4AI auth spike. Usage:
  python c4a.py login <site> [--manual]   # scripted (or headed manual) login, saves state
  python c4a.py fetch <url>               # URL -> markdown, auto login/re-login once
"""
import asyncio, os, shutil, sys
from urllib.parse import urlparse
from dotenv import load_dotenv
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator
from crawl4ai.content_filter_strategy import PruningContentFilter

load_dotenv()
# ponytail: state lives in WSL home (ext4); chmod 600 is a no-op on /mnt/c (drvfs)
STATE_DIR = os.path.expanduser("~/.c4a")
os.makedirs(STATE_DIR, mode=0o700, exist_ok=True)

# ponytail: per-site config dict; add a site = add an entry.
# logged-in proof: `ok` (html string) and/or `ok_cookie` (cookie name); `paywall` = html marker meaning gated.
SITES = {
    "hn": dict(
        host="news.ycombinator.com", login_url="https://news.ycombinator.com/login",
        user_sel="input[name=acct]", pass_sel="input[name=pw]", submit_sel="input[type=submit]",
        ok=">logout<", env=("HN_USER", "HN_PASS"), drop=".pagetop, .yclinks",
    ),
    "economist": dict(
        host="economist.com", login_url="https://myaccount.economist.com/s/login/",
        user_sel="input[name=username]", pass_sel="input[name=password]", submit_sel='button:has-text("Log in")',
        ok_cookie="sid_Client", env=("ECONOMIST_USER", "ECONOMIST_PASS"),
        paywall="Subscribe to read",  # ponytail: guess, confirm on a real article (task 4.x)
    ),
}
BLOCK_MARKERS = ("cf-mitigated", "challenge-platform", "Just a moment", "cf-chl")


def site_for(url):
    host = urlparse(url).hostname or ""
    return next((k for k, s in SITES.items() if host == s["host"] or host.endswith("." + s["host"])), None)


def state_path(site):
    return f"{STATE_DIR}/{site}_state.json"


def creds(site):
    names = SITES[site]["env"]
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        sys.exit(f"missing env vars: {', '.join(missing)}")
    return [os.environ[n] for n in names]


async def login(site, manual=False, warm=None):
    """Log in via on_browser_created hook, save storage_state (mode 600). Returns True on success."""
    s, path = SITES[site], state_path(site)
    user, pw = (None, None) if manual else creds(site)  # fail before any browser launch
    ok = False

    async def hook(browser, context=None, **kw):
        nonlocal ok
        ctx = context  # persistent ctx: browser is None, context is passed
        page = await ctx.new_page()
        await page.goto(s["login_url"], wait_until="domcontentloaded")
        if manual:
            print("Log in in the browser window (waiting up to 5 min)...", file=sys.stderr)
        else:
            await page.wait_for_selector(s["user_sel"])
            await page.fill(s["user_sel"], user)
            await page.fill(s["pass_sel"], pw)
            await page.click(s["submit_sel"])
        for _ in range(300 if manual else 20):  # poll for proof of login
            names = {c["name"] for c in await ctx.cookies()}
            try:
                html = await page.content()
            except Exception:  # mid-navigation
                html = ""
            if (s.get("ok") and s["ok"] in html) or s.get("ok_cookie") in names:
                if manual and warm:  # human solves the anti-bot captcha on `warm` url; cookie lands in state
                    print(f"Now solve any captcha on {warm} (waiting up to 5 min)...", file=sys.stderr)
                    await asyncio.sleep(8)  # let post-login redirects settle
                    for _ in range(3):
                        try:
                            await page.goto(warm, wait_until="domcontentloaded")
                            break
                        except Exception:
                            await asyncio.sleep(3)
                    for _ in range(300):
                        h = await page.content()
                        if not any(m in h for m in BLOCK_MARKERS + ("captcha-delivery",)) and len(h) > 20000:
                            break
                        await asyncio.sleep(1)
                await ctx.storage_state(path=path)
                os.chmod(path, 0o600)
                ok = True
                break
            await asyncio.sleep(1)
        await page.close()

    prof = f"{STATE_DIR}/user_data/{site}"
    shutil.rmtree(prof, ignore_errors=True)  # fresh profile, else stale cookies hide the login form
    cfg = BrowserConfig(headless=not manual, use_persistent_context=True, user_data_dir=prof)
    c = AsyncWebCrawler(config=cfg)
    c.crawler_strategy.set_hook("on_browser_created", hook)  # ponytail: `hooks=` kwarg is silently ignored in 0.9.6
    async with c:  # hook fires on start
        pass
    return ok


async def _get(url, site):
    state = state_path(site) if site and os.path.exists(state_path(site)) else None
    run = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        excluded_selector=SITES[site].get("drop") if site else None,
        excluded_tags=["nav", "header", "footer"],
        markdown_generator=DefaultMarkdownGenerator(content_filter=PruningContentFilter()),
    )
    async with AsyncWebCrawler(config=BrowserConfig(headless=True, storage_state=state)) as c:
        return await c.arun(url, config=run)


def classify(r, site):
    """-> (outcome, markdown). outcomes: ok | blocked | logged_out_or_paywalled | empty | failed"""
    html = r.html or ""
    if r.status_code == 403 or any(m in html for m in BLOCK_MARKERS):
        return "blocked", ""
    if not r.success:
        return "failed", r.error_message or ""
    cfg = SITES[site] if site else {}
    if (cfg.get("ok") and cfg["ok"] not in html) or (cfg.get("paywall") and cfg["paywall"] in html):
        return "logged_out_or_paywalled", ""
    md = (r.markdown.fit_markdown or r.markdown.raw_markdown or "").strip()
    return ("ok", md) if len(md) > 50 else ("empty", "")


async def fetch(url):
    site = site_for(url)
    if not site:
        print("no login config for this site: fetching unauthenticated", file=sys.stderr)
    if site and not os.path.exists(state_path(site)) and not await login(site):
        return "login_failed", ""
    out = classify(await _get(url, site), site)
    if out[0] == "logged_out_or_paywalled":  # expired or no session: one re-login, one retry
        print(f"session invalid: re-login {site}", file=sys.stderr)
        if not await login(site):
            return "login_failed", ""
        out = classify(await _get(url, site), site)
    return out


if __name__ == "__main__":
    cmd, *args = sys.argv[1:] or ["help"]
    if cmd == "login":
        good = asyncio.run(login(args[0], "--manual" in args, next((a for a in args[1:] if a.startswith("http")), None)))
        print("login ok" if good else "login FAILED")
        sys.exit(0 if good else 1)
    elif cmd == "fetch":
        outcome, md = asyncio.run(fetch(args[0]))
        print(f"[{outcome}]", file=sys.stderr)
        print(md)
        sys.exit(0 if outcome == "ok" else 1)
    else:
        print(__doc__)
