"""Report assembly helpers."""

from __future__ import annotations

from .stats import mean as _mean
from .stats import median as _median


def _normalize(value):
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def summarize(values):
    """Summarize an iterable of numbers.

    ``values`` may be any iterable of numbers, including a single-use
    generator or iterator such as ``(x for x in [1, 2, 3])``. It is consumed
    only once. For an empty iterable, return
    ``{"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}``.
    """
    collected = list(values)
    count = len(collected)
    if count == 0:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}
    average = _mean(collected)
    if isinstance(average, float) and average.is_integer():
        average = int(average)
    return {
        "count": count,
        "mean": average,
        "median": _normalize(_median(collected)),
        "min": min(collected),
        "max": max(collected),
    }
