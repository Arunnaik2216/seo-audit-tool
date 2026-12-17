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

No third-party packages are required; the tool uses only the Python standard
library (Python 3.10+).

```bash
python -m seo_audit.cli https://example.com
python -m seo_audit.cli https://example.com --json
```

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
python -m unittest discover -s tests -v
```

## Project structure

```text
seo_audit/
  auditor.py   # Fetching, HTML parsing and scoring logic
  cli.py       # Command-line interface
tests/
  test_auditor.py
  test_two_sum.py
  test_valid_parentheses.py
leetcode/
  two_sum.py             # Day 1 DSA: hash map
  valid_parentheses.py   # Day 2 DSA: stack
```

## Design notes

Fetching is separated from HTML parsing. `parse_html()` is a pure function
that takes HTML text and returns a scored result, so the core logic can be
unit tested without network access. `audit_url()` handles the network call
and converts HTTP/network errors into a reported result instead of crashing.

## Roadmap

- [x] Core auditor, CLI and unit tests
- [x] More checks: canonical URL, Open Graph tags, image alt text, robots meta
- [ ] FastAPI backend with `POST /audit`
- [ ] Store audit history in a database
- [ ] Caching, Docker and deployment
