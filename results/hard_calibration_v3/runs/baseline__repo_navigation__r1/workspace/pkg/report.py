"""Report assembly helpers."""

from __future__ import annotations

from .stats import mean, median


def _integral(value):
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def summarize(values):
    """Summarize a list of numbers.

    Returns a dict with exactly the keys ``count``, ``mean``, ``median``,
    ``min`` and ``max``:
    - ``count`` is ``len(values)``.
    - For an empty list, return
      ``{"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}``.
    - Otherwise ``min`` and ``max`` are the smallest/largest values
      (preserving their input values and numeric types); ``mean`` is the
      arithmetic mean (``sum(values) / len(values)``) and ``median`` is the
      middle value for odd length or the average of the two middle values for
      even length.
    - ``mean`` and ``median`` must be returned as ``int`` when their
      mathematical value is integral (for example ``2``, not ``2.0`` for
      ``[1, 2, 3]``), and as ``float`` otherwise. ``count`` is always an
      ``int``.
    """
    if not values:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}
    return {
        "count": len(values),
        "mean": _integral(mean(values)),
        "median": _integral(median(values)),
        "min": min(values),
        "max": max(values),
    }
