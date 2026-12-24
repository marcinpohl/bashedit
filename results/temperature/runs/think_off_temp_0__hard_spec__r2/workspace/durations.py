"""Duration formatting helpers."""

import re

_UNIT_SECONDS = {"h": 3600, "m": 60, "s": 1}
_PART_RE = re.compile(r"(\d+)([a-z])")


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

    total = 0
    seen = set()
    pos = 0
    for match in _PART_RE.finditer(compact):
        if match.start() != pos:
            raise ValueError(f"invalid duration: {text!r}")
        pos = match.end()
        value, unit = int(match.group(1)), match.group(2)
        if unit not in _UNIT_SECONDS:
            raise ValueError(f"unknown unit: {unit!r}")
        if unit in seen:
            raise ValueError(f"repeated unit: {unit!r}")
        seen.add(unit)
        total += value * _UNIT_SECONDS[unit]

    if pos != len(compact):
        raise ValueError(f"invalid duration: {text!r}")
    return total
