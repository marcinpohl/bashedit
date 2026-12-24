"""Report assembly helpers."""

from __future__ import annotations

from .stats import median


def _normalize(value):
    """Return an int when the numeric value is integral, else a float."""
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        return int(value) if value.is_integer() else value
    as_int = int(value)
    if as_int == value:
        return as_int
    return float(value)


def summarize(values):
    """Summarize an iterable of numbers, consuming it at most once.

    For an empty iterable, return
    ``{"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}``.
    Otherwise return a dict with exactly the keys ``count``, ``mean``,
    ``median``, ``min`` and ``max``: ``count`` is an int; ``min`` and ``max``
    preserve the input values and their numeric types; ``mean`` is the
    arithmetic mean and ``median`` is the middle value for odd length or the
    average of the two middle values for even length. Integral ``mean`` and
    ``median`` are returned as ``int`` and non-integral ones as ``float``.
    """
    collected = list(values)
    count = len(collected)
    if count == 0:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}

    minimum = maximum = collected[0]
    total = 0
    for value in collected:
        total += value
        if value < minimum:
            minimum = value
        if value > maximum:
            maximum = value

    average = _normalize(total / count)

    return {
        "count": count,
        "mean": average,
        "median": _normalize(median(collected)),
        "min": minimum,
        "max": maximum,
    }
