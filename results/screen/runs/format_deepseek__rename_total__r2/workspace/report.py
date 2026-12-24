from inventory import compute_total


def build_report(items):
    total = compute_total(items)
    return {"count": len(items), "total": total}
