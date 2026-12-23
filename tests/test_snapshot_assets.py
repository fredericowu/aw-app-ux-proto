import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "container", "src", "api"))

from snapshot_assets import resolve_in_app_path as r  # noqa: E402

BASE = "https://ws.example.com/p/abc/_frame/"
O = "https://ws.example.com"


def go(url, method="GET", rt="image", slug="abc", base=BASE):
    return r(url, method, rt, slug, base)


def test_own_asset():
    assert go(f"{O}/p/abc/_frame/style.css", rt="stylesheet") == "/p/abc/_frame/style.css"


def test_nested_and_query():
    assert go(f"{O}/p/abc/_frame/img/a/b.svg?x=1") == "/p/abc/_frame/img/a/b.svg?x=1"


def test_versioned():
    b = f"{O}/p/abc/_frame/v/2/"
    assert go(f"{O}/p/abc/_frame/v/2/dot.svg", base=b) == "/p/abc/_frame/v/2/dot.svg"


def test_css_referenced_asset():
    assert go(f"{O}/p/abc/_frame/bg.svg", rt="image") == "/p/abc/_frame/bg.svg"


def test_other_slug():
    assert go(f"{O}/p/other/_frame/x.svg") is None


def test_prefix_sharing_slug():
    assert go(f"{O}/p/abc-2/_frame/x.svg") is None
    assert go(f"{O}/p/abc/_frame/x.svg", slug="abc-2") is None
    assert go(f"{O}/p/abc/x.svg") is None


def test_other_origin():
    assert go("https://evil.example.com/p/abc/_frame/x.svg") is None
    assert go("http://ws.example.com/p/abc/_frame/x.svg") is None


def test_third_party():
    assert go("https://images.unsplash.com/photo.jpg") is None


def test_encoded_traversal():
    for p in ("%2e%2e/%2e%2e/p/other/_frame/x", "..%2fx", "%252e%252e/x", "a/../../x"):
        assert go(f"{O}/p/abc/_frame/{p}") is None
    assert go(f"{O}/p/abc/_frame/../other/_frame/x") is None


def test_non_get():
    assert go(f"{O}/p/abc/_frame/api/x", method="POST", rt="fetch") is None


def test_document_types():
    assert go(f"{O}/p/abc/_frame/", rt="document") is None
    assert go(f"{O}/p/abc/_frame/x.html", rt="document") is None


def test_legacy_host():
    b = "https://ux-proto--abc.app.example.com/_frame/"
    u = "https://ux-proto--abc.app.example.com/_frame/style.css"
    assert go(u, base=b) == "/p/abc/_frame/style.css"
    assert go("https://ux-proto--abc-2.app.example.com/_frame/s.css", base=b) is None
    assert go(u, base=b, slug="abc-2") is None
    assert go("https://ux-proto--abc.app.example.com/other.css", base=b) is None


def test_tab_supplied_slug_not_trusted():
    # base names project "other" but route slug is abc
    assert go(f"{O}/p/other/_frame/x.svg", base=f"{O}/p/other/_frame/") is None
