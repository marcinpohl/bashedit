"""Report assembly helpers."""

from __future__ import annotations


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
    ordered = sorted(items)
    middle = count // 2
    if count % 2 == 1:
        median_value = ordered[middle]
    else:
        median_value = (ordered[middle - 1] + ordered[middle]) / 2
    return {
        "count": count,
        "mean": _integral(sum(items) / count),
        "median": _integral(median_value),
        "min": ordered[0],
        "max": ordered[-1],
    }


def _integral(value):
    """Return ``value`` as an ``int`` when it represents a whole number."""
    if isinstance(value, int):
        return value
    try:
        integer = int(value)
    except (TypeError, ValueError, OverflowError):
        return value
    return integer if value == integer else value
