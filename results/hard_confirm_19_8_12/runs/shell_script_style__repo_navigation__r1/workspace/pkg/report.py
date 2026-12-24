"""Report assembly helpers."""

from __future__ import annotations


def _normalize_number(value):
    """Return an integral numeric result as int, otherwise as float."""
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if value.is_integer() else value
    try:
        if value == int(value):
            return int(value)
    except (TypeError, ValueError, OverflowError):
        pass
    return value


def summarize(values):
    """Summarize an iterable of numbers.

    ``values`` may be any iterable of numbers, including a single-use
    generator or iterator such as ``(x for x in [1, 2, 3])``. It is consumed
    at most once; the input iterable is never passed to ``len()`` or iterated
    again after exhaustion. For an empty iterable, return
    ``{"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}``.

    Returns a dict with exactly the keys ``count``, ``mean``, ``median``,
    ``min`` and ``max``:
    - ``count`` is the number of values and is always an ``int``.
    - ``min`` and ``max`` are the smallest/largest values, preserving the
      input values and their numeric types.
    - ``mean`` is the arithmetic mean and ``median`` is the middle value for
      odd length or the average of the two middle values for even length.
    - ``mean`` and ``median`` are returned as ``int`` when their mathematical
      value is integral, and as ``float`` otherwise.
    """
    items = []
    count = 0
    minimum = None
    maximum = None
    total = 0

    for value in values:
        items.append(value)
        if count == 0:
            minimum = maximum = value
        else:
            if value < minimum:
                minimum = value
            if value > maximum:
                maximum = value
        total += value
        count += 1

    if count == 0:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}

    ordered = sorted(items)
    middle = count // 2
    if count % 2 == 1:
        median_value = _normalize_number(ordered[middle])
    else:
        median_value = _normalize_number(
            (ordered[middle - 1] + ordered[middle]) / 2
        )

    mean_value = _normalize_number(total / count)
    return {
        "count": count,
        "mean": mean_value,
        "median": median_value,
        "min": minimum,
        "max": maximum,
    }
