"""Duration formatting helpers."""

import re

_PART = re.compile(r"(\d+)([hms])", re.IGNORECASE)
_MULTIPLIERS = {"h": 3600, "m": 60, "s": 1}


def parse_duration(text):
    """Parse a duration into seconds.

    Accepts concatenated integer units ``h``, ``m``, and ``s`` (for example
    ``1h30m``, ``2m``, ``45s``, or ``1h2m3s``). Units are case-insensitive and
    whitespace is ignored. Seconds may exceed 59. Empty input, text without a
    unit, unknown units, and repeated units raise ValueError.
    """
    compact = "".join(text.split())
    if not compact:
        raise ValueError("empty duration")

    total = 0
    seen = set()
    pos = 0
    while pos < len(compact):
        match = _PART.match(compact, pos)
        if not match:
            raise ValueError(f"invalid duration: {text!r}")
        value, unit = match.groups()
        unit = unit.lower()
        if unit in seen:
            raise ValueError(f"repeated unit: {unit!r}")
        seen.add(unit)
        total += int(value) * _MULTIPLIERS[unit]
        pos = match.end()
    return total
