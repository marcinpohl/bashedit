"""Report assembly helpers."""

from __future__ import annotations

from .stats import mean, median


def _as_int_if_integral(value):
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def summarize(values):
    """Summarize an iterable of numbers.

    ``values`` may be any iterable of numbers, including a single-use
    generator or iterator such as ``(x for x in [1, 2, 3])``. It is consumed
    exactly once. For an empty iterable, return all zeros.
    """
    items = list(values)
    count = len(items)
    if count == 0:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}
    return {
        "count": count,
        "mean": _as_int_if_integral(mean(items)),
        "median": _as_int_if_integral(median(items)),
        "min": min(items),
        "max": max(items),
    }
