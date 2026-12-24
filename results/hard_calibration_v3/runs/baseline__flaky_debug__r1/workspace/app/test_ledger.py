import copy
import unittest

from app.ledger import reconcile


class ReconcileVisibleTests(unittest.TestCase):
    def test_filters_pending_and_sorts_by_account(self):
        entries = [
            {"account": "beta", "id": "b1", "amount_cents": 5, "status": "posted"},
            {"account": "alpha", "id": "a2", "amount_cents": 10, "status": "posted"},
            {"account": "alpha", "id": "a1", "amount_cents": 7, "status": "pending"},
        ]
        got = reconcile(entries)
        self.assertEqual(
            [(entry["account"], entry["id"]) for entry in got],
            [("alpha", "a2"), ("beta", "b1")],
        )
        self.assertTrue(all(entry["status"] == "posted" for entry in got))

    def test_duplicate_keeps_last_posted_entry(self):
        entries = [
            {"account": "acme", "id": "1", "amount_cents": 100, "status": "posted"},
            {"account": "acme", "id": "1", "amount_cents": 250, "status": "posted"},
        ]
        got = reconcile(entries)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["amount_cents"], 250)

    def test_does_not_mutate_input(self):
        entries = [
            {"account": "beta", "id": "2", "amount_cents": 3, "status": "posted"},
            {"account": "alpha", "id": "1", "amount_cents": 4, "status": "posted"},
        ]
        before = copy.deepcopy(entries)
        reconcile(entries)
        self.assertEqual(entries, before)
