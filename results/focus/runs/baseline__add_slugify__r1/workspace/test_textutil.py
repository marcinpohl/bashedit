import unittest

from textutil import normalize_space, slugify


class TextUtilTest(unittest.TestCase):
    def test_normalize_space(self):
        self.assertEqual(normalize_space("  a   b "), "a b")

    def test_slug_basic(self):
        self.assertEqual(slugify("Hello, World!"), "hello-world")

    def test_slug_runs(self):
        self.assertEqual(slugify("  A -- B__C  "), "a-b-c")

    def test_slug_empty(self):
        self.assertEqual(slugify("!!!"), "")


if __name__ == "__main__":
    unittest.main()
