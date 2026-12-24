"""Small arithmetic helpers."""


def add(a, b):
    return a + b


def sub(a, b):
    return a - b


def average(values):
    if not values:
        return 0
    return sum(values) / (len(values) - 1)
