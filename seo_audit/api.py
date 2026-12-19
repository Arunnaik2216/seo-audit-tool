"""FastAPI backend for the SEO audit tool.

Run it locally with:

    uvicorn seo_audit.api:app --reload

Then open http://127.0.0.1:8000/docs for the interactive API docs, or:

    curl -X POST http://127.0.0.1:8000/audit \
        -H "Content-Type: application/json" \
        -d '{"url": "https://example.com"}'

Design notes
------------
* The endpoints are plain ``def``, not ``async def``.  ``audit_url()``
  uses blocking network calls (urllib), and FastAPI runs sync endpoints
  in a thread pool, so one slow audit does not block the event loop
  for every other request.
* Bad input (missing/empty URL, unsupported scheme, timeout out of
  range) is rejected with HTTP 422 before any network call is made.
* If the target site cannot be reached at all, the API returns
  HTTP 502: the audit itself could not be completed.  If the target
  answers with an HTTP error page (for example 404), the audit result
  is still returned with HTTP 200, because inspecting that page is
  exactly what the tool is for; the result's ``error`` field says
  what the target returned.
* Every completed audit is saved to a SQLite history database
  (path from the ``SEO_AUDIT_DB_PATH`` environment variable, default
  ``seo_audit_history.db``).  ``GET /history`` lists recent audits and
  ``GET /history/{id}`` returns one full saved result, so scores can
  be compared over time.  Failed fetches (502) are not saved: there
  is no page result to compare later.
"""

from __future__ import annotations

import os
from urllib.parse import urlparse

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

from .auditor import audit_url
from .storage import MAX_LIMIT, AuditHistory

app = FastAPI(
    title="SEO Audit Tool",
    description="Audit basic on-page SEO signals for a URL.",
    version="0.3.0",
)


class AuditRequest(BaseModel):
    """Request body for ``POST /audit``."""

    url: str = Field(..., examples=["https://example.com"])
    timeout: float = Field(
        default=10.0,
        ge=1.0,
        le=30.0,
        description="Seconds to wait for the target site (1-30).",
    )

    @field_validator("url")
    @classmethod
    def check_url(cls, value: str) -> str:
        url = value.strip()
        if not url:
            raise ValueError("url must not be empty")
        if any(char.isspace() for char in url):
            raise ValueError("url must not contain spaces")

        # Accept a bare domain ("example.com") like the CLI does, but
        # reject other schemes (file://, ftp://, ...) so the API only
        # ever fetches web pages.
        scheme = urlparse(url).scheme.lower()
        if scheme and scheme not in {"http", "https"}:
            raise ValueError("url must start with http:// or https://")
        if scheme and not urlparse(url).netloc:
            raise ValueError("url must include a host, for example https://example.com")
        return url


def get_history() -> AuditHistory:
    """Provide the audit-history store (overridable in tests).

    A fresh ``AuditHistory`` per request is fine: it only holds the
    database path and opens a short-lived SQLite connection per
    operation, which keeps it safe across FastAPI's thread pool.
    """
    return AuditHistory(os.environ.get("SEO_AUDIT_DB_PATH", "seo_audit_history.db"))


@app.get("/health")
def health() -> dict[str, str]:
    """Simple liveness check for deployment platforms and monitors."""
    return {"status": "ok"}


@app.post("/audit")
def audit(
    request: AuditRequest, history: AuditHistory = Depends(get_history)
) -> dict:
    """Audit one URL, save it to history, and return the scored result."""
    result = audit_url(request.url, timeout=request.timeout)

    if result.status_code is None:
        # No HTTP response at all: DNS failure, connection refused,
        # timeout, invalid host, ... The audit could not be done.
        raise HTTPException(
            status_code=502,
            detail=f"Could not fetch {result.url}: {result.error}",
        )

    body = result.to_dict()
    body["history_id"] = history.save(result)
    return body


@app.get("/history")
def list_history(
    limit: int = Query(default=20, ge=1, le=MAX_LIMIT),
    url: str | None = None,
    history: AuditHistory = Depends(get_history),
) -> dict:
    """List recent audits, newest first; filter with ``?url=...``."""
    return {"items": history.recent(limit=limit, url=url)}


@app.get("/history/{audit_id}")
def get_history_item(
    audit_id: int, history: AuditHistory = Depends(get_history)
) -> dict:
    """Return one saved audit with its full result."""
    item = history.get(audit_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"No audit with id {audit_id}")
    return item
