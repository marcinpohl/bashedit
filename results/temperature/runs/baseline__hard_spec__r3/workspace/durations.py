"""Duration formatting helpers."""

import re

_UNIT_SECONDS = {"h": 3600, "m": 60, "s": 1}
_PART = re.compile(r"(\d+)([hms])", re.IGNORECASE)


def parse_duration(text):
    """Parse a duration into seconds.

    Accepts concatenated integer units ``h``, ``m``, and ``s`` (for example
    ``1h30m``, ``2m``, ``45s``, or ``1h2m3s``). Units are case-insensitive and
    whitespace is ignored. Seconds may exceed 59. Empty input, text without a
    unit, unknown units, and repeated units raise ValueError.
    """
    compact = re.sub(r"\s+", "", text)
    if not compact:
        raise ValueError("empty duration")

    total = 0
    seen = set()
    pos = 0
    while pos < len(compact):
        match = _PART.match(compact, pos)
        if match is None:
            raise ValueError(f"invalid duration: {text!r}")
        amount, unit = match.groups()
        unit = unit.lower()
        if unit in seen:
            raise ValueError(f"repeated unit: {unit!r}")
        seen.add(unit)
        total += int(amount) * _UNIT_SECONDS[unit]
        pos = match.end()
    return total
