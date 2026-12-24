"""Report assembly helpers."""

from __future__ import annotations

from .stats import mean, median


def _divide(total, count):
    """Divide exactly when possible, returning int for integral results."""
    if isinstance(total, int):
        if total % count == 0:
            return total // count
        return total / count
    result = total / count
    if isinstance(result, float) and result.is_integer():
        return int(result)
    return result


def summarize(values):
    """Summarize an iterable of numbers, consuming it at most once.

    Returns a dict with exactly the keys ``count``, ``mean``, ``median``,
    ``min`` and ``max``. An empty iterable yields zeros for every key.
    ``mean`` and ``median`` are returned as ``int`` when integral and as
    ``float`` otherwise; ``min`` and ``max`` preserve input values and types.
    """
    items = list(values)
    count = len(items)
    if count == 0:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}

    ordered = sorted(items)
    middle = count // 2
    if count % 2 == 1:
        median_value = ordered[middle]
        if isinstance(median_value, float) and median_value.is_integer():
            median_value = int(median_value)
    else:
        median_value = _divide(ordered[middle - 1] + ordered[middle], 2)

    return {
        "count": count,
        "mean": _divide(sum(items), count),
        "median": median_value,
        "min": min(items),
        "max": max(items),
    }
