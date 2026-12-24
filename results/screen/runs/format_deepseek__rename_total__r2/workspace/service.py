from inventory import compute_total
from report import build_report


def summary(items):
    return build_report(items), compute_total(items)
