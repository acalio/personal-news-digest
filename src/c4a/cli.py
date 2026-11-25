"""Typer CLI: the only place that prints errors and picks exit codes."""
import asyncio, sys
from typing import Annotated, Optional
import typer
from dotenv import load_dotenv
from .core import Outcome, fetch as _fetch, login as _login
from .sites import ConfigError, load_sites

app = typer.Typer(add_completion=False, help="Authenticated URL -> markdown via Crawl4AI.")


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
):
    """Log in and save the session."""
    try:
        sites = load_sites()
        if site not in sites:
            _die(f"unknown site '{site}'; configured: {', '.join(sites)}")
        good = asyncio.run(_login(sites[site], manual, warm))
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
