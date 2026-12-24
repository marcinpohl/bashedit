"""Inventory totals."""


def compute_total(items):
    return sum(item["price"] * item["qty"] for item in items)
