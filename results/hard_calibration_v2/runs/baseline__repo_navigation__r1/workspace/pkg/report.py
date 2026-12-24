"""Report assembly helpers."""

from __future__ import annotations

from .stats import mean, median


def summarize(values):
    """Summarize a list of numbers.

    Returns a dict with exactly the keys ``count``, ``mean``, ``median``,
    ``min`` and ``max``:
    - ``count`` is ``len(values)``.
    - For an empty list, return
      ``{"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}``.
    - Otherwise ``min`` and ``max`` are the smallest/largest values
      (preserving their numeric types), ``mean`` is the arithmetic mean
      (``sum(values) / len(values)``), and ``median`` is the middle value for
      odd length or the average of the two middle values for even length
      (as computed by ``pkg.stats.median``).
    """
    if not values:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}
    return {
        "count": len(values),
        "mean": mean(values),
        "median": median(values),
        "min": min(values),
        "max": max(values),
    }
