import unittest

from seo_audit.auditor import parse_html


GOOD_HTML = """
<!doctype html>
<html>
  <head>
    <title>Python Backend Projects for Beginners</title>
    <meta name="description" content="Learn Python backend development by building practical projects with APIs, databases, testing and deployment step by step.">
  </head>
  <body>
    <h1>Python Backend Projects</h1>
    <h2>Getting started</h2>
    <h2>What you will build</h2>
  </body>
</html>
"""


class ParseHtmlTests(unittest.TestCase):
    def test_good_page_scores_high(self) -> None:
        result = parse_html("https://example.com", GOOD_HTML, 200, 120)

        self.assertEqual(result.title, "Python Backend Projects for Beginners")
        self.assertEqual(result.h1, ["Python Backend Projects"])
        self.assertEqual(result.h2_count, 2)
        self.assertEqual(result.score, 100)
        self.assertTrue(all(result.checks.values()))

    def test_missing_signals_fail_checks(self) -> None:
        result = parse_html("https://example.com", "<html><body>Hello</body></html>", 200, 3000)

        self.assertIsNone(result.title)
        self.assertIsNone(result.meta_description)
        self.assertFalse(result.checks["has_title"])
        self.assertFalse(result.checks["has_single_h1"])
        self.assertFalse(result.checks["fast_response"])
        self.assertLess(result.score, 50)

    def test_multiple_h1_tags_fail_single_h1_check(self) -> None:
        html = "<title>A reasonable page title</title><h1>One</h1><h1>Two</h1>"
        result = parse_html("https://example.com", html, 200, 100)

        self.assertEqual(result.h1, ["One", "Two"])
        self.assertFalse(result.checks["has_single_h1"])


if __name__ == "__main__":
    unittest.main()
