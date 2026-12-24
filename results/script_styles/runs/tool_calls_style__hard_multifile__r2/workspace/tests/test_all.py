import unittest

from app.cli import render
from app.inventory import calculate_total
from app.pricing import discounted_total
from app.report import build_report


class AppTest(unittest.TestCase):
    def test_total(self):
        items = [{"price": 2, "qty": 3}, {"price": 5, "qty": 1}]
        self.assertEqual(calculate_total(items), 11)

    def test_discount_and_render(self):
        items = [{"price": 10, "qty": 2}]
        self.assertEqual(discounted_total(items, 25), 15.0)
        self.assertEqual(build_report(items), {"count": 1, "total": 20})
        self.assertEqual(render(items), "count=1 total=20")


if __name__ == "__main__":
    unittest.main()
