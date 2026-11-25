from types import SimpleNamespace as N
from c4a import classify

def r(html="<p>x</p>", status=200, md="word " * 40, ok=True):
    return N(html=html, status_code=status, success=ok, error_message="", markdown=N(fit_markdown=md, raw_markdown=md))

def test_blocked_status():   assert classify(r(status=403), "hn")[0] == "blocked"
def test_blocked_marker():   assert classify(r(html="<title>Just a moment</title>"), None)[0] == "blocked"
def test_paywall():          assert classify(r(html="<a>login</a>"), "hn")[0] == "logged_out_or_paywalled"
def test_empty():            assert classify(r(html=">logout<", md="hi"), "hn")[0] == "empty"
def test_ok():               assert classify(r(html=">logout<"), "hn")[0] == "ok"
def test_unconfigured_ok():  assert classify(r(), None)[0] == "ok"
