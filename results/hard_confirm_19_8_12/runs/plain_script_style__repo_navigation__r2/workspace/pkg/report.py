"""Report assembly helpers."""

from __future__ import annotations

from .stats import mean, median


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
    collected = list(values)
    count = len(collected)
    if count == 0:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}

    ordered = sorted(collected)
    middle = count // 2
    if count % 2 == 1:
        median_value = ordered[middle]
    else:
        median_value = _average(
            ordered[middle - 1] + ordered[middle], 2
        )

    return {
        "count": count,
        "mean": _int_if_integral(_average(sum(collected), count)),
        "median": _int_if_integral(median_value),
        "min": min(collected),
        "max": max(collected),
    }


def _average(total, count):
    if isinstance(total, int):
        if total % count == 0:
            return total // count
        return total / count
    return total / count


def _int_if_integral(value):
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value
