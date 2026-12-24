from app.inventory import calculate_total


def build_report(items):
    total = calculate_total(items)
    return {"count": len(items), "total": total}
