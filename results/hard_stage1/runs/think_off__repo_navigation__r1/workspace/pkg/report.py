"""Report assembly helpers."""

from __future__ import annotations

from numbers import Integral


def _as_number(value):
    """Return ``value`` as an ``int`` when integral, otherwise a ``float``."""
    if isinstance(value, Integral):
        return int(value)
    number = float(value)
    if number.is_integer():
        return int(number)
    return number


def _middle_value(values):
    """Return the median of a non-empty list of numbers."""
    ordered = sorted(values)
    count = len(ordered)
    middle = count // 2
    if count % 2 == 1:
        return ordered[middle]
    low = ordered[middle - 1]
    high = ordered[middle]
    average = (low + high) / 2
    if isinstance(average, float) and average.is_integer():
        return int(average)
    return average


def summarize(values):
    """Summarize an iterable of numbers in a single pass.

    ``values`` may be any iterable of numbers, including a single-use
    generator or iterator such as ``(x for x in [1, 2, 3])``. It is consumed
    at most once: ``len()`` is never called on it and it is not iterated again
    after exhaustion. For an empty iterable, return
    ``{"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}``.

    Returns a dict with exactly the keys ``count``, ``mean``, ``median``,
    ``min`` and ``max``:
    - ``count`` is the number of values and is always an ``int``.
    - ``min`` and ``max`` are the smallest/largest values (preserving their
      input values and numeric types).
    - ``mean`` is the arithmetic mean and ``median`` is the middle value for
      odd length or the average of the two middle values for even length.
    - ``mean`` and ``median`` are returned as ``int`` when their mathematical
      value is integral (for example ``2``, not ``2.0`` for ``[1, 2, 3]``),
      and as ``float`` otherwise.
    """
    collected = []
    for value in values:
        collected.append(value)

    count = len(collected)
    if count == 0:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}

    count = int(count)
    total = collected[0]
    smallest = collected[0]
    largest = collected[0]
    for value in collected[1:]:
        total = total + value
        if value < smallest:
            smallest = value
        if value > largest:
            largest = value

    return {
        "count": count,
        "mean": _as_number(total / count),
        "median": _as_number(_middle_value(collected)),
        "min": smallest,
        "max": largest,
    }
