"""Typer CLI: the only place that prints errors and picks exit codes."""
import asyncio, sys
from typing import Annotated, Optional
import typer
from dotenv import load_dotenv
from .classify import classify_all as _classify
from .core import Outcome, fetch as _fetch, login as _login
from .gmail import fetch_unread
from .sites import ConfigError, load_sites
from .sync import sync_all as _sync

app = typer.Typer(add_completion=False, help="Authenticated URL -> markdown via Crawl4AI.")
gmail_app = typer.Typer(add_completion=False, help="Gmail -> markdown via the gog binary.")
app.add_typer(gmail_app, name="gmail")


def _die(msg):
    print(msg, file=sys.stderr)
    raise typer.Exit(1)


@app.callback()
def main():
    load_dotenv()


@app.command()
def login(
    site: Annotated[str, typer.Argument(help="Site name from sites.toml.")],
    manual: Annotated[bool, typer.Option(help="Headed browser, log in by hand.")] = False,
    warm: Annotated[Optional[str], typer.Option(help="With --manual: URL to solve a captcha on.")] = None,
    agent: Annotated[bool, typer.Option(help="Let an LLM agent (OpenRouter) drive the login form.")] = False,
):
    """Log in and save the session."""
    try:
        sites = load_sites()
        if site not in sites:
            _die(f"unknown site '{site}'; configured: {', '.join(sites)}")
        good = asyncio.run(_login(sites[site], manual, warm, agent))
    except ConfigError as e:
        _die(str(e))
    print("login ok" if good else "login FAILED")
    raise typer.Exit(0 if good else 1)


@app.command()
def fetch(url: Annotated[str, typer.Argument(help="Page URL.")]):
    """Fetch URL as markdown (stdout); outcome label on stderr."""
    try:
        outcome, md = asyncio.run(_fetch(url, load_sites()))
    except ConfigError as e:
        _die(str(e))
    print(f"[{outcome}]", file=sys.stderr)
    print(md)
    raise typer.Exit(0 if outcome == Outcome.OK else 1)


@gmail_app.command("fetch")
def gmail_fetch(
    last: Annotated[int, typer.Option(help="Number of unread inbox emails.")] = 10,
):
    """Print the last N unread inbox emails as markdown."""
    try:
        md = fetch_unread(last)
    except ConfigError as e:
        _die(str(e))
    if md:
        print(md)


@app.command()
def sync(
    source: Annotated[Optional[list[str]], typer.Option("--source", "-s", help="Source name from sources.toml (repeatable).")] = None,
    url: Annotated[Optional[list[str]], typer.Option("--url", "-u", help="Extra URL to fetch and store (repeatable).")] = None,
):
    """Batch-fetch configured sources with watermark tracking."""
    try:
        saved = asyncio.run(_sync(only_sources=source or (), extra_urls=url or ()))
    except ConfigError as e:
        _die(str(e))
    for p in saved:
        print(p)
    print(f"[sync: {len(saved)} saved]", file=sys.stderr)


@app.command()
def classify(
    source: Annotated[Optional[list[str]], typer.Option("--source", "-s", help="Source name from sources.toml (repeatable).")] = None,
    reclassify: Annotated[bool, typer.Option("--reclassify", help="Reclassify documents already in classifications.jsonl.")] = False,
    model: Annotated[Optional[str], typer.Option("--model", "-m", help="Override OpenRouter model from sources.toml.")] = None,
):
    """Classify downloaded documents by topic, reading_type, and priority."""
    try:
        new_rows, report = asyncio.run(_classify(only_sources=source or (), reclassify=reclassify, model=model))
    except ConfigError as e:
        _die(str(e))
    print(report)
    print(f"[classify: {len(new_rows)} classified]", file=sys.stderr)
