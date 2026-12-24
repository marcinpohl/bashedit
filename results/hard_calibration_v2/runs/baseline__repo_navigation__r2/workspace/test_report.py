import unittest

import pkg
from pkg.report import summarize


class ReportVisibleTests(unittest.TestCase):
    def test_summarize_basic(self):
        self.assertEqual(
            summarize([1, 2, 3]),
            {"count": 3, "mean": 2, "median": 2, "min": 1, "max": 3},
        )

    def test_package_level_import(self):
        from pkg import summarize as package_summarize

        self.assertEqual(
            package_summarize([4, 8]),
            {"count": 2, "mean": 6, "median": 6, "min": 4, "max": 8},
        )
        self.assertEqual(
            pkg.summarize([5]),
            {"count": 1, "mean": 5, "median": 5, "min": 5, "max": 5},
        )
