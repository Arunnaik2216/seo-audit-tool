import unittest

from seo_audit.auditor import parse_html


GOOD_HTML = """
<!doctype html>
<html>
  <head>
    <title>Python Backend Projects for Beginners</title>
    <meta name="description" content="Learn Python backend development by building practical projects with APIs, databases, testing and deployment step by step.">
    <link rel="canonical" href="https://example.com/python-backend-projects">
    <meta property="og:title" content="Python Backend Projects">
    <meta property="og:description" content="Build Python backend projects step by step.">
  </head>
  <body>
    <h1>Python Backend Projects</h1>
    <img src="diagram.png" alt="Backend architecture diagram">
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

    def test_canonical_open_graph_and_alt_text_are_reported(self) -> None:
        result = parse_html("https://example.com", GOOD_HTML, 200, 120)

        self.assertEqual(
            result.canonical_url, "https://example.com/python-backend-projects"
        )
        self.assertEqual(result.og_title, "Python Backend Projects")
        self.assertEqual(result.image_count, 1)
        self.assertEqual(result.images_missing_alt, 0)
        self.assertTrue(result.checks["has_canonical"])
        self.assertTrue(result.checks["has_open_graph"])
        self.assertTrue(result.checks["images_have_alt_text"])
        self.assertTrue(result.checks["indexable"])

    def test_noindex_and_missing_alt_fail_checks(self) -> None:
        html = (
            '<meta name="robots" content="noindex, nofollow">'
            '<img src="a.png"><img src="b.png" alt="">'
            '<img src="c.png" alt="A chart">'
        )
        result = parse_html("https://example.com", html, 200, 100)

        self.assertEqual(result.robots_meta, "noindex, nofollow")
        self.assertEqual(result.image_count, 3)
        self.assertEqual(result.images_missing_alt, 2)
        self.assertFalse(result.checks["indexable"])
        self.assertFalse(result.checks["images_have_alt_text"])
        self.assertFalse(result.checks["has_canonical"])
        self.assertFalse(result.checks["has_open_graph"])


if __name__ == "__main__":
    unittest.main()
