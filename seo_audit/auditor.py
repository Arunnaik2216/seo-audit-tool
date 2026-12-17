"""Core SEO auditing logic.

The auditor intentionally uses only the Python standard library so the
project is easy to run anywhere.  Fetching is kept separate from HTML
parsing, which makes the parsing and scoring logic simple to unit test
without making network requests.
"""

from __future__ import annotations

import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
from typing import Any


@dataclass
class AuditResult:
    """Result of auditing one URL."""

    url: str
    status_code: int | None
    response_time_ms: int | None
    title: str | None
    meta_description: str | None
    h1: list[str] = field(default_factory=list)
    h2_count: int = 0
    canonical_url: str | None = None
    og_title: str | None = None
    og_description: str | None = None
    robots_meta: str | None = None
    image_count: int = 0
    images_missing_alt: int = 0
    checks: dict[str, bool] = field(default_factory=dict)
    score: int = 0
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable representation of the result."""
        return asdict(self)


class _SEOHTMLParser(HTMLParser):
    """Extract the small set of SEO signals this project checks."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.meta_description: str | None = None
        self.h1: list[str] = []
        self.h2_count = 0
        self.canonical_url: str | None = None
        self.og_title: str | None = None
        self.og_description: str | None = None
        self.robots_meta: str | None = None
        self.image_count = 0
        self.images_missing_alt = 0
        self._current_tag: str | None = None
        self._current_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag == "meta":
            attributes = {name.lower(): (value or "") for name, value in attrs}
            name = attributes.get("name", "").lower()
            prop = attributes.get("property", "").lower()
            content = attributes.get("content", "").strip() or None
            if name == "description":
                self.meta_description = content
            elif name == "robots":
                self.robots_meta = content.lower() if content else None
            elif prop == "og:title":
                self.og_title = content
            elif prop == "og:description":
                self.og_description = content
        elif tag == "link":
            attributes = {name.lower(): (value or "") for name, value in attrs}
            if "canonical" in attributes.get("rel", "").lower().split():
                self.canonical_url = attributes.get("href", "").strip() or None
        elif tag == "img":
            attributes = {name.lower(): (value or "") for name, value in attrs}
            self.image_count += 1
            if not attributes.get("alt", "").strip():
                self.images_missing_alt += 1
        elif tag in {"title", "h1"}:
            self._current_tag = tag
            self._current_text = []
        elif tag == "h2":
            self.h2_count += 1

    def handle_data(self, data: str) -> None:
        if self._current_tag is not None:
            self._current_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag != self._current_tag:
            return

        text = " ".join("".join(self._current_text).split())
        if tag == "title" and text:
            self.title_parts.append(text)
        elif tag == "h1" and text:
            self.h1.append(text)

        self._current_tag = None
        self._current_text = []

    @property
    def title(self) -> str | None:
        return self.title_parts[0] if self.title_parts else None


def _score(checks: dict[str, bool]) -> int:
    """Convert boolean checks into a simple 0-100 score."""
    if not checks:
        return 0
    passed = sum(1 for value in checks.values() if value)
    return round(passed / len(checks) * 100)


def parse_html(url: str, html: str, status_code: int, response_time_ms: int) -> AuditResult:
    """Parse HTML and score basic on-page SEO signals.

    This function is pure (no network access), so tests can pass sample
    HTML directly.
    """
    parser = _SEOHTMLParser()
    parser.feed(html)
    parser.close()

    title = parser.title
    meta_description = parser.meta_description
    checks = {
        "status_ok": 200 <= status_code < 300,
        "has_title": bool(title),
        "title_length_ok": bool(title and 10 <= len(title) <= 60),
        "has_meta_description": bool(meta_description),
        "meta_description_length_ok": bool(
            meta_description and 50 <= len(meta_description) <= 160
        ),
        "has_single_h1": len(parser.h1) == 1,
        "has_h2": parser.h2_count > 0,
        "fast_response": response_time_ms < 2000,
        "has_canonical": bool(parser.canonical_url),
        "has_open_graph": bool(parser.og_title and parser.og_description),
        # No robots meta is fine; "noindex" means search engines should
        # not index the page, which is usually a problem for public pages.
        "indexable": not (parser.robots_meta and "noindex" in parser.robots_meta),
        # Pages with no images pass: there is no missing alt text to fix.
        "images_have_alt_text": parser.images_missing_alt == 0,
    }

    return AuditResult(
        url=url,
        status_code=status_code,
        response_time_ms=response_time_ms,
        title=title,
        meta_description=meta_description,
        h1=parser.h1,
        h2_count=parser.h2_count,
        canonical_url=parser.canonical_url,
        og_title=parser.og_title,
        og_description=parser.og_description,
        robots_meta=parser.robots_meta,
        image_count=parser.image_count,
        images_missing_alt=parser.images_missing_alt,
        checks=checks,
        score=_score(checks),
    )


def audit_url(url: str, timeout: float = 10.0) -> AuditResult:
    """Fetch ``url`` and audit the returned HTML.

    Network and HTTP errors are returned in the result instead of being
    raised, because an audit tool should report a broken page rather than
    crash on it.
    """
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "seo-audit-tool/0.1 (+https://github.com/Arunnaik2216/seo-audit-tool)"},
    )

    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status_code = int(response.status)
            charset = response.headers.get_content_charset() or "utf-8"
            html = response.read().decode(charset, errors="replace")
            final_url = response.geturl()
    except urllib.error.HTTPError as exc:
        # An HTTP error page can still contain useful HTML to inspect.
        charset = exc.headers.get_content_charset() if exc.headers else None
        html = exc.read().decode(charset or "utf-8", errors="replace")
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        result = parse_html(url, html, int(exc.code), elapsed_ms)
        result.error = f"HTTP {exc.code}: {exc.reason}"
        return result
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        return AuditResult(
            url=url,
            status_code=None,
            response_time_ms=elapsed_ms,
            title=None,
            meta_description=None,
            checks={"status_ok": False},
            score=0,
            error=str(exc),
        )

    elapsed_ms = round((time.perf_counter() - started) * 1000)
    return parse_html(final_url, html, status_code, elapsed_ms)
