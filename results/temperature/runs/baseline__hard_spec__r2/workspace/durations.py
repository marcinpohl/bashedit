"""Duration formatting helpers."""

import re


def parse_duration(text):
    """Parse a duration into seconds.

    Accepts concatenated integer units ``h``, ``m``, and ``s`` (for example
    ``1h30m``, ``2m``, ``45s``, or ``1h2m3s``). Units are case-insensitive and
    whitespace is ignored. Seconds may exceed 59. Empty input, text without a
    unit, unknown units, and repeated units raise ValueError.
    """
    if not isinstance(text, str):
        raise ValueError("duration must be a string")

    compact = re.sub(r"\s+", "", text).lower()
    if not compact or not re.fullmatch(r"(?:\d+[hms])+", compact):
        raise ValueError(f"invalid duration: {text!r}")

    multipliers = {"h": 3600, "m": 60, "s": 1}
    seen = set()
    total = 0
    for amount, unit in re.findall(r"(\d+)([hms])", compact):
        if unit in seen:
            raise ValueError(f"repeated unit {unit!r} in duration: {text!r}")
        seen.add(unit)
        total += int(amount) * multipliers[unit]
    return total
