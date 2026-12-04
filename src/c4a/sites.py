"""Site definitions from sites.toml (shipped default, per-site override in ~/.c4a/sites.toml)."""
import tomllib
from dataclasses import MISSING, dataclass, fields
from importlib.resources import files
from pathlib import Path
from urllib.parse import urlparse

STATE_DIR = Path.home() / ".c4a"


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Site:
    name: str
    host: str
    login_url: str
    env: tuple
    user_sel: str = ""  # empty selectors -> LLM agent login
    pass_sel: str = ""
    submit_sel: str = ""
    ok: str = ""
    ok_cookie: str = ""
    paywall: str = ""
    drop: str = ""


_REQUIRED = [f.name for f in fields(Site) if f.default is MISSING]


def _parse(text, origin):
    out = {}
    for name, d in tomllib.loads(text).items():
        miss = [k for k in _REQUIRED if k != "name" and k not in d]
        if miss:
            raise ConfigError(f"site '{name}': missing {miss[0]} ({origin})")
        out[name] = Site(name=name, **{**d, "env": tuple(d["env"])})
    return out


def load_sites(user_file=None):
    sites = _parse(files("c4a").joinpath("sites.toml").read_text(), "default")
    user_file = Path(user_file) if user_file else STATE_DIR / "sites.toml"
    if user_file.exists():
        sites.update(_parse(user_file.read_text(), str(user_file)))
    return sites


def site_for(url, sites):
    host = urlparse(url).hostname or ""
    return next((s for s in sites.values() if host == s.host or host.endswith("." + s.host)), None)
