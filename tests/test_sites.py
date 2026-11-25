import pytest
from c4a.sites import ConfigError, load_sites, site_for

MIN = 'host="h.com"\nlogin_url="u"\nuser_sel="a"\npass_sel="b"\nsubmit_sel="c"\nenv=["X"]\n'


def test_defaults(tmp_path):
    s = load_sites(tmp_path / "none.toml")
    assert {"hn", "economist"} <= s.keys() and s["hn"].env == ("HN_USER", "HN_PASS")


def test_missing_field(tmp_path):
    f = tmp_path / "s.toml"
    f.write_text('[x]\nhost="h"\n')
    with pytest.raises(ConfigError, match="site 'x': missing login_url"):
        load_sites(f)


def test_override_and_add(tmp_path):
    f = tmp_path / "s.toml"
    f.write_text(f"[hn]\n{MIN}[new]\n{MIN}")
    s = load_sites(f)
    assert s["hn"].host == "h.com" and "new" in s and "economist" in s


def test_site_for():
    s = load_sites("/nonexistent")
    assert site_for("https://www.economist.com/x", s).name == "economist"
    assert site_for("https://example.org", s) is None
