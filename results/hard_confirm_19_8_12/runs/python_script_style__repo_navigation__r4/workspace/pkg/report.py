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
    values = list(values)
    if not values:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}
    count = len(values)
    mean_value = mean(values)
    median_value = median(values)
    if isinstance(mean_value, float) and mean_value.is_integer():
        mean_value = int(mean_value)
    if isinstance(median_value, float) and median_value.is_integer():
        median_value = int(median_value)
    return {
        "count": count,
        "mean": mean_value,
        "median": median_value,
        "min": min(values),
        "max": max(values),
    }
