# SEO Audit Tool

A small Python tool that audits basic on-page SEO signals for a URL. It is
being built step by step as a backend portfolio project: first as a clean,
tested command-line tool, then as a FastAPI service with a database, caching,
Docker and deployment.

## What it checks

- HTTP status code
- Response time
- Page title and title length
- Meta description and its length
- H1 headings (exactly one is ideal)
- Whether H2 headings are present
- Canonical URL
- Open Graph title and description (used when a page is shared)
- Robots meta tag (`noindex` fails the indexable check)
- Image alt text (counts images with missing or empty `alt`)
- A simple 0–100 score based on the checks above

## Run it

The CLI needs no third-party packages; it uses only the Python standard
library (Python 3.10+).

```bash
python -m seo_audit.cli https://example.com
python -m seo_audit.cli https://example.com --json
```

## Run the API

The FastAPI backend exposes the same auditor over HTTP:

```bash
pip install -r requirements.txt
uvicorn seo_audit.api:app --reload
```

- `GET /health` — returns `{"status": "ok"}`
- `POST /audit` — body `{"url": "https://example.com"}` (optional
  `timeout`, 1–30 seconds); returns the scored audit as JSON
- Interactive docs at http://127.0.0.1:8000/docs

```bash
curl -X POST http://127.0.0.1:8000/audit \
    -H "Content-Type: application/json" \
    -d '{"url": "https://example.com"}'
```

Invalid input (empty URL, non-http(s) scheme, timeout out of range) is
rejected with HTTP 422 before any fetch. A target site that cannot be
reached at all returns HTTP 502; a target that answers with an error page
(for example 404) still returns its audit result, with the `error` field
explaining what the target returned.

Example output:

```text
URL: https://example.com
Status: 200
Response time: 120 ms
Score: 88/100
Title: Example Domain
...
```

## Run the tests

```bash
pip install -r requirements.txt httpx   # httpx is needed for API tests
python -m unittest discover -s tests -v
```

API tests patch `audit_url`, so the whole suite runs without network
access. Without FastAPI installed, the API tests skip and the rest still run.

## Project structure

```text
seo_audit/
  auditor.py   # Fetching, HTML parsing and scoring logic
  cli.py       # Command-line interface
  api.py       # FastAPI backend: GET /health, POST /audit
tests/
  test_auditor.py
  test_api.py
  test_two_sum.py
  test_valid_parentheses.py
  test_merge_two_sorted_lists.py
leetcode/
  two_sum.py                  # Day 1 DSA: hash map
  valid_parentheses.py        # Day 2 DSA: stack
  merge_two_sorted_lists.py   # Day 3 DSA: linked-list pointers
```

## Design notes

Fetching is separated from HTML parsing. `parse_html()` is a pure function
that takes HTML text and returns a scored result, so the core logic can be
unit tested without network access. `audit_url()` handles the network call
and converts HTTP/network errors into a reported result instead of crashing.
The API endpoints are plain `def`, not `async def`: fetching is blocking, so
FastAPI runs them in a thread pool and one slow audit cannot block the event
loop for other requests.

## Roadmap

- [x] Core auditor, CLI and unit tests
- [x] More checks: canonical URL, Open Graph tags, image alt text, robots meta
- [x] FastAPI backend with `POST /audit` and `GET /health`
- [ ] Store audit history in a database
- [ ] Caching, Docker and deployment
