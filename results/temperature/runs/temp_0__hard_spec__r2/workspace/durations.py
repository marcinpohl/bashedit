"""Duration formatting helpers."""

import re

_UNIT_SECONDS = {"h": 3600, "m": 60, "s": 1}
_TOKEN = re.compile(r"(\d+)([hms])", re.IGNORECASE)


def parse_duration(text):
    """Parse a duration into seconds.

    Accepts concatenated integer units ``h``, ``m``, and ``s`` (for example
    ``1h30m``, ``2m``, ``45s``, or ``1h2m3s``). Units are case-insensitive and
    whitespace is ignored. Seconds may exceed 59. Empty input, text without a
    unit, unknown units, and repeated units raise ValueError.
    """
    if not isinstance(text, str):
        raise ValueError("duration must be a string")
    compact = "".join(text.split()).lower()
    if not compact:
        raise ValueError("empty duration")

    total = 0
    seen = set()
    position = 0
    for match in _TOKEN.finditer(compact):
        if match.start() != position:
            raise ValueError(f"invalid duration: {text!r}")
        value, unit = match.groups()
        if unit in seen:
            raise ValueError(f"repeated unit {unit!r}")
        seen.add(unit)
        total += int(value) * _UNIT_SECONDS[unit]
        position = match.end()
    if position != len(compact):
        raise ValueError(f"invalid duration: {text!r}")
    return total
