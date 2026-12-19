"""Tests for the FastAPI endpoints.

``audit_url`` is patched in these tests so they never touch the
network: they test the API layer (validation, status codes, JSON
shape), while tests/test_auditor.py tests the auditing logic itself.
"""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    from fastapi.testclient import TestClient

    from seo_audit.api import app, get_history
    from seo_audit.auditor import parse_html
    from seo_audit.storage import AuditHistory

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
        # Point the API at a throwaway history database for each test.
        self.tmp = tempfile.TemporaryDirectory()
        self.history = AuditHistory(Path(self.tmp.name) / "history.db")
        app.dependency_overrides[get_history] = lambda: self.history
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        self.tmp.cleanup()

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
        # The completed audit was saved to history.
        self.assertEqual(self.history.count(), 1)
        saved = self.history.get(body["history_id"])
        self.assertEqual(saved["result"]["url"], "https://example.com")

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
        # A failed fetch is not saved to history.
        self.assertEqual(self.history.count(), 0)

    def test_history_endpoints(self) -> None:
        fake_result = parse_html("https://example.com", GOOD_HTML, 200, 120)
        with patch("seo_audit.api.audit_url", return_value=fake_result):
            self.client.post("/audit", json={"url": "https://example.com"})
            self.client.post("/audit", json={"url": "https://example.com"})

        response = self.client.get("/history")
        self.assertEqual(response.status_code, 200)
        items = response.json()["items"]
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["score"], 100)  # newest first

        limited = self.client.get("/history", params={"limit": 1})
        self.assertEqual(len(limited.json()["items"]), 1)

        filtered = self.client.get(
            "/history", params={"url": "https://other.example"}
        )
        self.assertEqual(filtered.json()["items"], [])

        one = self.client.get(f"/history/{items[0]['id']}")
        self.assertEqual(one.status_code, 200)
        self.assertEqual(one.json()["result"]["url"], "https://example.com")

    def test_history_missing_id_is_404_and_bad_limit_is_422(self) -> None:
        self.assertEqual(self.client.get("/history/999").status_code, 404)
        self.assertEqual(
            self.client.get("/history", params={"limit": 0}).status_code, 422
        )


if __name__ == "__main__":
    unittest.main()
