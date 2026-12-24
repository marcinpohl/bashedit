from inventory import calculate_total
from report import build_report


def summary(items):
    return build_report(items), calculate_total(items)

