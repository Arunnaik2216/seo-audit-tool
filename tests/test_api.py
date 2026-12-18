"""Tests for the FastAPI endpoints.

``audit_url`` is patched in these tests so they never touch the
network: they test the API layer (validation, status codes, JSON
shape), while tests/test_auditor.py tests the auditing logic itself.
"""

import unittest
from unittest.mock import patch

try:
    from fastapi.testclient import TestClient

    from seo_audit.api import app
    from seo_audit.auditor import parse_html

    HAS_FASTAPI = True
except ImportError:  # pragma: no cover - depends on environment
    HAS_FASTAPI = False


GOOD_HTML = """
<html><head>
<title>Python Backend Projects for Beginners</title>
<meta name="description" content="Learn Python backend development by building practical projects with APIs, databases, testing and deployment step by step.">
<link rel="canonical" href="https://example.com/">
<meta property="og:title" content="Python Backend Projects">
<meta property="og:description" content="Build Python backend projects step by step.">
</head><body>
<h1>Python Backend Projects</h1>
<h2>Getting started</h2>
</body></html>
"""


@unittest.skipUnless(HAS_FASTAPI, "fastapi/httpx not installed; see README")
class ApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_health(self) -> None:
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_audit_returns_scored_result(self) -> None:
        fake_result = parse_html("https://example.com", GOOD_HTML, 200, 120)
        with patch("seo_audit.api.audit_url", return_value=fake_result) as mock:
            response = self.client.post("/audit", json={"url": "https://example.com"})

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["url"], "https://example.com")
        self.assertEqual(body["status_code"], 200)
        self.assertEqual(body["score"], 100)
        self.assertTrue(body["checks"]["has_title"])
        mock.assert_called_once_with("https://example.com", timeout=10.0)

    def test_audit_rejects_bad_input_without_fetching(self) -> None:
        bad_bodies = [
            {},  # url missing
            {"url": ""},  # url empty
            {"url": "ftp://example.com"},  # unsupported scheme
            {"url": "https://exa mple.com"},  # space in url
            {"url": "https://example.com", "timeout": 0},  # timeout too small
            {"url": "https://example.com", "timeout": 999},  # timeout too large
        ]
        with patch("seo_audit.api.audit_url") as mock:
            for body in bad_bodies:
                with self.subTest(body=body):
                    response = self.client.post("/audit", json=body)
                    self.assertEqual(response.status_code, 422)
            mock.assert_not_called()

    def test_unreachable_site_returns_502(self) -> None:
        from seo_audit.auditor import AuditResult

        fake_result = AuditResult(
            url="https://does-not-exist.example",
            status_code=None,
            response_time_ms=50,
            title=None,
            meta_description=None,
            checks={"status_ok": False},
            score=0,
            error="<urlopen error Name or service not known>",
        )
        with patch("seo_audit.api.audit_url", return_value=fake_result):
            response = self.client.post(
                "/audit", json={"url": "https://does-not-exist.example"}
            )

        self.assertEqual(response.status_code, 502)
        self.assertIn("Could not fetch", response.json()["detail"])


if __name__ == "__main__":
    unittest.main()
