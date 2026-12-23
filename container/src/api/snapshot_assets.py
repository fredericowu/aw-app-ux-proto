"""Pure resolver: which sub-resource requests of a faithful-screenshot render
may be answered from inside this app instead of the public URL.

No Playwright and no ``main`` import, so it is unit-testable in CI. The slug
is always the server's route parameter, never the tab-supplied base; the base
is used only to compare origins.
"""

from __future__ import annotations

from urllib.parse import unquote, urlsplit

_CHILD_HOST_PREFIX = "ux-proto--"
_BLOCKED_TYPES = {"document"}


def _origin(parts) -> tuple[str, str, int | None] | None:
    try:
        port = parts.port
    except ValueError:
        return None
    scheme = (parts.scheme or "").lower()
    host = (parts.hostname or "").lower()
    if scheme not in ("http", "https") or not host:
        return None
    if port is None:
        port = 443 if scheme == "https" else 80
    return scheme, host, port


def _has_dotdot(path: str) -> bool:
    # Decode up to twice so %2e%2e and %252e%252e are both caught.
    cur = path
    for _ in range(3):
        if any(seg == ".." for seg in cur.replace("\\", "/").split("/")):
            return True
        nxt = unquote(cur)
        if nxt == cur:
            return False
        cur = nxt
    return True  # still decoding after 3 rounds: refuse


def resolve_in_app_path(
    url: str, method: str, resource_type: str, slug: str, base: str,
) -> str | None:
    """Return the in-app path (+query) for a request that belongs to *slug*'s
    own frontend, else None (caller lets the request continue unchanged)."""
    if not slug or "/" in slug or method.upper() != "GET":
        return None
    if resource_type in _BLOCKED_TYPES:
        return None
    req = urlsplit(url)
    base_parts = urlsplit(base)
    req_origin = _origin(req)
    if req_origin is None or req_origin != _origin(base_parts):
        return None
    if _has_dotdot(req.path):
        return None
    decoded = unquote(req.path)

    host = (req.hostname or "").lower()
    if host.split(".")[0] == f"{_CHILD_HOST_PREFIX}{slug}".lower():
        # Legacy child-subdomain host: bare /_frame/...
        if not decoded.startswith("/_frame/"):
            return None
        out = f"/p/{slug}{req.path}"
    else:
        if not decoded.startswith(f"/p/{slug}/_frame/"):
            return None
        out = req.path
    return out + (f"?{req.query}" if req.query else "")
