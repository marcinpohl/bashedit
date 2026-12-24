from app.inventory import calculate_total


def discounted_total(items, discount_pct):
    return calculate_total(items) * (100 - discount_pct) / 100
