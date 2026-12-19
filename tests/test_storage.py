"""Tests for the SQLite audit-history storage.

Each test uses a temporary database file, so nothing touches the
real history file and tests can run in any order.
"""

import tempfile
import unittest
from pathlib import Path

from seo_audit.auditor import parse_html
from seo_audit.storage import AuditHistory

HTML = """
<html><head><title>Python Backend Projects for Beginners</title></head>
<body><h1>Python Backend Projects</h1></body></html>
"""


class AuditHistoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.history = AuditHistory(Path(self.tmp.name) / "history.db")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_save_and_read_back_full_result(self) -> None:
        result = parse_html("https://example.com", HTML, 200, 120)
        audit_id = self.history.save(result)

        item = self.history.get(audit_id)
        self.assertIsNotNone(item)
        self.assertEqual(item["id"], audit_id)
        self.assertEqual(item["result"]["url"], "https://example.com")
        self.assertEqual(item["result"]["score"], result.score)
        self.assertIn("created_at", item)

    def test_recent_is_newest_first_and_filterable_by_url(self) -> None:
        self.history.save(parse_html("https://a.example", HTML, 200, 100))
        self.history.save(parse_html("https://b.example", HTML, 200, 100))
        self.history.save(parse_html("https://a.example", HTML, 404, 100))

        recent = self.history.recent()
        self.assertEqual(
            [row["url"] for row in recent],
            ["https://a.example", "https://b.example", "https://a.example"],
        )
        only_a = self.history.recent(url="https://a.example")
        self.assertEqual(len(only_a), 2)
        self.assertEqual(only_a[0]["status_code"], 404)

    def test_limit_is_respected_and_validated(self) -> None:
        for _ in range(3):
            self.history.save(parse_html("https://example.com", HTML, 200, 100))
        self.assertEqual(len(self.history.recent(limit=2)), 2)
        with self.assertRaises(ValueError):
            self.history.recent(limit=0)
        with self.assertRaises(ValueError):
            self.history.recent(limit=10_000)

    def test_missing_id_returns_none_and_count_tracks_saves(self) -> None:
        self.assertIsNone(self.history.get(999))
        self.assertEqual(self.history.count(), 0)
        self.history.save(parse_html("https://example.com", HTML, 200, 100))
        self.assertEqual(self.history.count(), 1)

    def test_url_with_sql_text_is_stored_as_data(self) -> None:
        # Parameterised queries: this must be saved as a plain string,
        # not executed, and the table must still exist afterwards.
        tricky = "https://example.com/'; DROP TABLE audits; --"
        self.history.save(parse_html(tricky, HTML, 200, 100))
        rows = self.history.recent(url=tricky)
        self.assertEqual(len(rows), 1)
        self.assertEqual(self.history.count(), 1)


if __name__ == "__main__":
    unittest.main()
