import unittest
from app.parsing import parse_trending_date, parse_tags

class TestParsing(unittest.TestCase):
    def test_parse_trending_date_iso(self):
        d = parse_trending_date("2025-10-31")
        self.assertIsNotNone(d)
        self.assertEqual(d.year, 2025)

    def test_parse_tags_pipe(self):
        tags = parse_tags('a|b|c')
        self.assertEqual(tags, ["a","b","c"])

    def test_parse_tags_none(self):
        self.assertEqual(parse_tags("[none]"), [])

if __name__ == "__main__":
    unittest.main()
