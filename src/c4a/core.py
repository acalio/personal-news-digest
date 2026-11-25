"""Login + fetch. No side effects at import, no sys.exit: errors are exceptions, the CLI maps them to exit codes."""
import asyncio, os, shutil, sys
from enum import StrEnum
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator
from crawl4ai.content_filter_strategy import PruningContentFilter
from .sites import STATE_DIR, ConfigError, site_for

BLOCK_MARKERS = ("cf-mitigated", "challenge-platform", "Just a moment", "cf-chl")


class Outcome(StrEnum):
    OK = "ok"
    BLOCKED = "blocked"
    LOGGED_OUT = "logged_out_or_paywalled"
    EMPTY = "empty"
    FAILED = "failed"
    LOGIN_FAILED = "login_failed"


class MissingCredentials(ConfigError):
    pass


def state_path(site):
    # ponytail: state lives in WSL home (ext4); chmod 600 is a no-op on /mnt/c (drvfs)
    STATE_DIR.mkdir(mode=0o700, exist_ok=True)
    return f"{STATE_DIR}/{site.name}_state.json"


def creds(site):
    missing = [n for n in site.env if not os.environ.get(n)]
    if missing:
        raise MissingCredentials(f"missing env vars: {', '.join(missing)}")
    return [os.environ[n] for n in site.env]


async def login(site, manual=False, warm=None):
    """Log in via on_browser_created hook, save storage_state (mode 600). Returns True on success."""
    s, path = site, state_path(site)
    user, pw = (None, None) if manual else creds(site)  # fail before any browser launch
    ok = False

    async def hook(browser, context=None, **kw):
        nonlocal ok
        ctx = context  # persistent ctx: browser is None, context is passed
        page = await ctx.new_page()
        await page.goto(s.login_url, wait_until="domcontentloaded")
        if manual:
            print("Log in in the browser window (waiting up to 5 min)...", file=sys.stderr)
        else:
            await page.wait_for_selector(s.user_sel)
            await page.fill(s.user_sel, user)
            await page.fill(s.pass_sel, pw)
            await page.click(s.submit_sel)
        for _ in range(300 if manual else 20):  # poll for proof of login
            names = {c["name"] for c in await ctx.cookies()}
            try:
                html = await page.content()
            except Exception:  # mid-navigation
                html = ""
            if (s.ok and s.ok in html) or (s.ok_cookie and s.ok_cookie in names):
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

    prof = f"{STATE_DIR}/user_data/{site.name}"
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
        excluded_selector=(site.drop or None) if site else None,
        excluded_tags=["nav", "header", "footer"],
        markdown_generator=DefaultMarkdownGenerator(content_filter=PruningContentFilter()),
    )
    async with AsyncWebCrawler(config=BrowserConfig(headless=True, storage_state=state)) as c:
        return await c.arun(url, config=run)


def classify(r, site):
    """-> (Outcome, markdown)."""
    html = r.html or ""
    if r.status_code == 403 or any(m in html for m in BLOCK_MARKERS):
        return Outcome.BLOCKED, ""
    if not r.success:
        return Outcome.FAILED, r.error_message or ""
    if site and ((site.ok and site.ok not in html) or (site.paywall and site.paywall in html)):
        return Outcome.LOGGED_OUT, ""
    md = (r.markdown.fit_markdown or r.markdown.raw_markdown or "").strip()
    return (Outcome.OK, md) if len(md) > 50 else (Outcome.EMPTY, "")


async def fetch(url, sites, log=lambda m: print(m, file=sys.stderr)):
    site = site_for(url, sites)
    if not site:
        log("no login config for this site: fetching unauthenticated")
    if site and not os.path.exists(state_path(site)) and not await login(site):
        return Outcome.LOGIN_FAILED, ""
    out = classify(await _get(url, site), site)
    if out[0] == Outcome.LOGGED_OUT:  # expired or no session: one re-login, one retry
        log(f"session invalid: re-login {site.name}")
        if not await login(site):
            return Outcome.LOGIN_FAILED, ""
        out = classify(await _get(url, site), site)
    return out
