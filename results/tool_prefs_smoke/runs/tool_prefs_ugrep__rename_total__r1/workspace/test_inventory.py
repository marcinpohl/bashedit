import unittest

from inventory import calculate_total
from report import build_report


class InventoryTest(unittest.TestCase):
    def test_total(self):
        items = [{"price": 2, "qty": 3}, {"price": 5, "qty": 1}]
        self.assertEqual(calculate_total(items), 11)

    def test_report(self):
        items = [{"price": 2, "qty": 3}]
        self.assertEqual(build_report(items), {"count": 1, "total": 6})


if __name__ == "__main__":
    unittest.main()
