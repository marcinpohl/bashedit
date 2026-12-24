import unittest

from pipeline import finalize_record, helper_01


class PipelineTest(unittest.TestCase):
    def test_helper(self):
        self.assertEqual(helper_01(2), 6)

    def test_finalize_amount(self):
        record = {"amount_cents": 1234, "status": "Open", "note": None}
        self.assertEqual(finalize_record(record), {"amount": 12.34, "status": "open"})

    def test_finalize_cancel(self):
        record = {"amount_cents": 99, "status": "cancel"}
        self.assertEqual(finalize_record(record), {"amount": 0.99, "status": "cancelled"})


if __name__ == "__main__":
    unittest.main()
