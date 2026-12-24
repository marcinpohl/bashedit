"""Report assembly helpers."""

from __future__ import annotations

from .stats import mean, median


def _normalize(value):
    """Return an int when a float value is mathematically integral."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _average(a, b):
    """Return the arithmetic mean of two numbers, normalized."""
    if isinstance(a, int) and isinstance(b, int):
        total = a + b
        quotient, remainder = divmod(total, 2)
        return quotient if remainder == 0 else total / 2
    return _normalize((a + b) / 2)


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
    items = list(values)
    count = len(items)
    if count == 0:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}

    total = sum(items)
    if isinstance(total, int):
        quotient, remainder = divmod(total, count)
        avg = quotient if remainder == 0 else total / count
    else:
        avg = _normalize(total / count)

    ordered = sorted(items)
    middle = count // 2
    if count % 2 == 1:
        med = _normalize(ordered[middle])
    else:
        med = _average(ordered[middle - 1], ordered[middle])

    return {
        "count": count,
        "mean": avg,
        "median": med,
        "min": min(items),
        "max": max(items),
    }
