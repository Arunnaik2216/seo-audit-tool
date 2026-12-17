"""Command-line interface for the SEO audit tool."""

from __future__ import annotations

import argparse
import json
import sys

from .auditor import AuditResult, audit_url


def _print_text(result: AuditResult) -> None:
    print(f"URL: {result.url}")
    print(f"Status: {result.status_code}")
    print(f"Response time: {result.response_time_ms} ms")
    print(f"Score: {result.score}/100")
    print(f"Title: {result.title or '(missing)'}")
    print(f"Meta description: {result.meta_description or '(missing)'}")
    print(f"H1: {result.h1 or '(missing)'}")
    print(f"H2 count: {result.h2_count}")
    print(f"Canonical URL: {result.canonical_url or '(missing)'}")
    print(f"Open Graph title: {result.og_title or '(missing)'}")
    print(f"Robots meta: {result.robots_meta or '(none)'}")
    print(f"Images: {result.image_count} ({result.images_missing_alt} missing alt text)")
    print("Checks:")
    for name, passed in result.checks.items():
        print(f"  {'PASS' if passed else 'FAIL'}  {name}")
    if result.error:
        print(f"Error: {result.error}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit basic on-page SEO signals for a URL.")
    parser.add_argument("url", help="URL to audit, for example https://example.com")
    parser.add_argument("--json", action="store_true", help="Print the result as JSON")
    parser.add_argument("--timeout", type=float, default=10.0, help="Request timeout in seconds")
    args = parser.parse_args(argv)

    result = audit_url(args.url, timeout=args.timeout)
    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        _print_text(result)

    return 0 if result.error is None else 1


if __name__ == "__main__":
    sys.exit(main())
