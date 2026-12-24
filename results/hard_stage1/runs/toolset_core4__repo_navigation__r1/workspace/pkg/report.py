"""Report assembly helpers."""

from __future__ import annotations



def _as_integral_number(value):
    """Return ``value`` as an ``int`` if it is mathematically integral."""
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if value.is_integer() else value
    try:
        integer = int(value)
    except (TypeError, ValueError, OverflowError):
        return value
    return integer if value == integer else value


def summarize(values):
    """Summarize an iterable of numbers.

    ``values`` may be any iterable of numbers, including a single-use
    generator or iterator such as ``(x for x in [1, 2, 3])``. It is consumed
    exactly once. For an empty iterable, return
    ``{"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}``.
    """
    items = list(values)
    count = len(items)
    if count == 0:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}

    total = sum(items)
    if isinstance(total, int):
        if total % count == 0:
            mean_value = total // count
        else:
            mean_value = total / count
    else:
        mean_value = _as_integral_number(total / count)

    ordered = sorted(items)
    middle = count // 2
    if count % 2 == 1:
        median_value = _as_integral_number(ordered[middle])
    else:
        median_value = _as_integral_number((ordered[middle - 1] + ordered[middle]) / 2)

    return {
        "count": count,
        "mean": mean_value,
        "median": median_value,
        "min": min(items),
        "max": max(items),
    }
