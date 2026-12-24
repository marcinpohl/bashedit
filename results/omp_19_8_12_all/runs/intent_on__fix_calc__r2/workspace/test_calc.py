import unittest

from calc import add, average, sub


class CalcTest(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(2, 3), 5)

    def test_sub(self):
        self.assertEqual(sub(5, 2), 3)

    def test_average_many(self):
        self.assertEqual(average([2, 4, 6]), 4)

    def test_average_single(self):
        self.assertEqual(average([5]), 5)

    def test_average_empty(self):
        self.assertEqual(average([]), 0)


if __name__ == "__main__":
    unittest.main()
