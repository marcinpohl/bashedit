import unittest

from durations import parse_duration


class DurationTest(unittest.TestCase):
    def test_compound(self):
        self.assertEqual(parse_duration("1h30m"), 5400)
        self.assertEqual(parse_duration("1h2m3s"), 3723)

    def test_single_units(self):
        self.assertEqual(parse_duration("2m"), 120)
        self.assertEqual(parse_duration("45s"), 45)
        self.assertEqual(parse_duration("90s"), 90)

    def test_whitespace_and_case(self):
        self.assertEqual(parse_duration(" 2H 5M "), 7500)

    def test_rejects_invalid(self):
        for bad in ["", "10", "1x", "1h1h", "abc"]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_duration(bad)


if __name__ == "__main__":
    unittest.main()
