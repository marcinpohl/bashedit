"""Report assembly helpers."""

from __future__ import annotations

from fractions import Fraction


def _exact(value):
    """Return ``value`` as an exact Fraction, or None when not exact."""
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            return None
        return Fraction(value)
    if isinstance(value, Fraction):
        return value
    return None


def _integral_or_float(value):
    """Return ``value`` as ``int`` when integral, else as ``float``."""
    if isinstance(value, int) and not isinstance(value, bool):
        return int(value)
    if isinstance(value, Fraction):
        if value.denominator == 1:
            return value.numerator
        return float(value)
    if isinstance(value, float):
        if value.is_integer():
            return int(value)
        return value
    if value == int(value):
        return int(value)
    return float(value)


def summarize(values):
    """Summarize an iterable of numbers.

    ``values`` may be any iterable of numbers, including a single-use
    generator or iterator such as ``(x for x in [1, 2, 3])``. It must be
    consumed at most once: do not call ``len()`` on it and do not iterate it
    again after exhaustion. For an empty iterable, return
    ``{"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}``.

    Returns a dict with exactly the keys ``count``, ``mean``, ``median``,
    ``min`` and ``max``:
    - ``count`` is the number of values.
    - ``min`` and ``max`` are the smallest/largest values
      (preserving their input values and numeric types); ``mean`` is the
      arithmetic mean and ``median`` is the middle value for odd length or the
      average of the two middle values for even length.
    - ``mean`` and ``median`` must be returned as ``int`` when their
      mathematical value is integral (for example ``2``, not ``2.0`` for
      ``[1, 2, 3]``), and as ``float`` otherwise. ``count`` is always an
      ``int``.
    """
    items = []
    total = None
    minimum = maximum = None
    count = 0
    for value in values:
        items.append(value)
        exact = _exact(value)
        if exact is None:
            total = None
        elif total is not None:
            total = exact if count == 0 else total + exact
        if count == 0:
            minimum = maximum = value
        else:
            if value < minimum:
                minimum = value
            if value > maximum:
                maximum = value
        count += 1

    if count == 0:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}

    ordered = sorted(items)
    if count % 2 == 1:
        median = _integral_or_float(ordered[count // 2])
    else:
        low = _exact(ordered[count // 2 - 1])
        high = _exact(ordered[count // 2])
        if low is not None and high is not None:
            median = _integral_or_float((low + high) / 2)
        else:
            median = (ordered[count // 2 - 1] + ordered[count // 2]) / 2
            if median.is_integer():
                median = int(median)

    if total is None:
        mean = sum(items) / count
        if mean.is_integer():
            mean = int(mean)
    else:
        mean = _integral_or_float(total / count)

    return {
        "count": count,
        "mean": mean,
        "median": median,
        "min": minimum,
        "max": maximum,
    }
