"""URL normalization.

Two URLs that mean the same page must become the same text, because the
hash of the normalized URL is the page's identity everywhere: in the
task list, in the seen set and in the pages table.
"""

import hashlib
import posixpath
import re
from urllib.parse import parse_qsl, quote, unquote, urlencode, urljoin, urlsplit, urlunsplit

DEFAULT_PORTS = {"http": 80, "https": 443}

# Parameters that only track where a visitor came from.
TRACKING_PREFIXES = ("utm_",)
TRACKING_NAMES = frozenset({"fbclid", "gclid", "msclkid", "mc_cid", "mc_eid", "ref", "ref_src"})

_SAFE_PATH = "/:@!$&'()*+,;=-._~"


class NotCrawlable(ValueError):
    """The text is not an http or https URL."""


def _is_tracking(name: str) -> bool:
    lowered = name.lower()
    return lowered in TRACKING_NAMES or lowered.startswith(TRACKING_PREFIXES)


def normalize_url(
    url: str,
    *,
    base: str | None = None,
    keep_params: list[str] | None = None,
) -> str:
    """Return the canonical form of `url`.

    - resolved against `base` when it is relative;
    - scheme and host in lower case; default port and fragment removed;
    - `.` and `..` resolved; percent-encoding made uniform;
    - tracking parameters removed, the rest sorted;
    - when `keep_params` is given, every other parameter is removed too.
    """
    absolute = urljoin(base, url.strip()) if base else url.strip()
    parts = urlsplit(absolute)

    scheme = parts.scheme.lower()
    if scheme not in DEFAULT_PORTS or not parts.hostname:
        raise NotCrawlable(url)

    host = parts.hostname.lower().rstrip(".")
    if ":" in host:  # IPv6 literal
        host = f"[{host}]"
    port = parts.port
    netloc = host if port in (None, DEFAULT_PORTS[scheme]) else f"{host}:{port}"

    path = quote(unquote(parts.path or "/"), safe=_SAFE_PATH)
    path = re.sub(r"/{2,}", "/", path)  # normpath keeps a leading "//"
    trailing_slash = path.endswith("/")
    path = posixpath.normpath(path)
    if path == ".":
        path = "/"
    if trailing_slash and not path.endswith("/"):
        path += "/"
    if not path.startswith("/"):
        path = "/" + path

    pairs = [
        (name, value)
        for name, value in parse_qsl(parts.query, keep_blank_values=True)
        if not _is_tracking(name) and (keep_params is None or name in keep_params)
    ]
    query = urlencode(sorted(pairs))

    return urlunsplit((scheme, netloc, path, query, ""))


def url_hash(normalized_url: str) -> str:
    """Identity of a normalized URL: 64 hexadecimal characters."""
    return hashlib.sha256(normalized_url.encode("utf-8")).hexdigest()


def host_of(url: str) -> str:
    """The host name of a URL, in lower case, without the port."""
    return (urlsplit(url).hostname or "").lower()


def origin_of(url: str) -> str:
    """Scheme, host and port: where robots.txt lives and what the rate limit counts."""
    parts = urlsplit(url)
    return f"{parts.scheme.lower()}://{parts.netloc.lower()}"
