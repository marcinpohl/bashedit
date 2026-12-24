"""Duration formatting helpers."""

import re

_UNITS = {"h": 3600, "m": 60, "s": 1}
_PART_RE = re.compile(r"(\d+)([hms])")


def parse_duration(text):
    """Parse a duration into seconds.

    Accepts concatenated integer units ``h``, ``m``, and ``s`` (for example
    ``1h30m``, ``2m``, ``45s``, or ``1h2m3s``). Units are case-insensitive and
    whitespace is ignored. Seconds may exceed 59. Empty input, text without a
    unit, unknown units, and repeated units raise ValueError.
    """
    compact = "".join(text.split()).lower()
    if not compact:
        raise ValueError("empty duration")

    parts = _PART_RE.findall(compact)
    if "".join(number + unit for number, unit in parts) != compact:
        raise ValueError("invalid duration")

    seen = set()
    total = 0
    for number, unit in parts:
        if unit in seen:
            raise ValueError("repeated duration unit")
        seen.add(unit)
        total += int(number) * _UNITS[unit]
    return total
