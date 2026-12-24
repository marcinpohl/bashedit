"""Duration formatting helpers."""

import re

_PART_RE = re.compile(r"(\d+)([hms])", re.IGNORECASE)
_FACTORS = {"h": 3600, "m": 60, "s": 1}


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
    position = 0
    while position < len(compact):
        match = _PART_RE.match(compact, position)
        if match is None:
            raise ValueError(f"invalid duration: {text!r}")
        amount, unit = match.groups()
        unit = unit.lower()
        if unit in seen:
            raise ValueError(f"repeated unit: {unit}")
        seen.add(unit)
        total += int(amount) * _FACTORS[unit]
        position = match.end()
    return total
