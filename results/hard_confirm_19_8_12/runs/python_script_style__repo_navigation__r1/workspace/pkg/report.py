"""Report assembly helpers."""

from __future__ import annotations


def _integral_if_whole(value):
    """Return an int when *value*'s mathematical value is integral."""
    if isinstance(value, float):
        if value.is_integer():
            return int(value)
        return value
    if isinstance(value, int):
        return value
    try:
        if value == int(value):
            return int(value)
    except (TypeError, ValueError, OverflowError):
        pass
    return value


def summarize(values):
    """Summarize an iterable of numbers, consuming it at most once.

    ``values`` may be any iterable of numbers, including a single-use
    generator or iterator. For an empty iterable, all reported values are
    zero. ``min`` and ``max`` preserve the input values and their numeric
    types; ``mean`` and ``median`` are returned as ``int`` when their
    mathematical value is integral, and as ``float`` otherwise.
    """
    items = list(values)
    count = len(items)
    if count == 0:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}

    ordered = sorted(items)
    middle = count // 2
    if count % 2 == 1:
        median = ordered[middle]
    else:
        median = (ordered[middle - 1] + ordered[middle]) / 2

    return {
        "count": count,
        "mean": _integral_if_whole(sum(items) / count),
        "median": _integral_if_whole(median),
        "min": min(items),
        "max": max(items),
    }
