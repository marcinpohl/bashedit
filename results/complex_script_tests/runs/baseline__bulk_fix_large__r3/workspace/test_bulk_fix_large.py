import importlib
import unittest


class BulkFixLargeTest(unittest.TestCase):
    def test_average_all_modules(self):
        for i in range(1, 31):
            mod = importlib.import_module(f"mod_{i:02d}")
            self.assertEqual(mod.average([2, 4]), 3)
            self.assertEqual(mod.average([5]), 5)


if __name__ == "__main__":
    unittest.main()
