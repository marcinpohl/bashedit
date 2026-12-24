"""Report assembly helpers."""

from __future__ import annotations

from .stats import mean, median


def _normalize_number(value):
    """Return integral floats as ints, leaving other values unchanged."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def summarize(values):
    """Summarize an iterable of numbers.

    ``values`` may be any iterable of numbers, including a single-use
    generator or iterator such as ``(x for x in [1, 2, 3])``. It is consumed
    once. For an empty iterable, return
    ``{"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}``.

    Returns a dict with exactly the keys ``count``, ``mean``, ``median``,
    ``min`` and ``max``. ``mean`` and ``median`` are ``int`` when their
    mathematical value is integral, and ``float`` otherwise.
    """
    items = list(values)
    count = len(items)
    if count == 0:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}
    return {
        "count": count,
        "mean": _normalize_number(mean(items)),
        "median": _normalize_number(median(items)),
        "min": min(items),
        "max": max(items),
    }
