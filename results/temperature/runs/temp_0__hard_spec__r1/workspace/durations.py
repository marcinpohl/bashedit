"""Duration formatting helpers."""

import re

_PART = re.compile(r"(\d+)([hms])")
_FACTORS = {"h": 3600, "m": 60, "s": 1}


def parse_duration(text):
    """Parse a duration into seconds.

    Accepts concatenated integer units ``h``, ``m``, and ``s`` (for example
    ``1h30m``, ``2m``, ``45s``, or ``1h2m3s``). Units are case-insensitive and
    whitespace is ignored. Seconds may exceed 59. Empty input, text without a
    unit, unknown units, and repeated units raise ValueError.
    """
    cleaned = "".join(text.split()).lower()
    if not cleaned:
        raise ValueError("empty duration")

    parts = []
    position = 0
    for match in _PART.finditer(cleaned):
        if match.start() != position:
            raise ValueError(f"invalid duration: {text!r}")
        parts.append((int(match.group(1)), match.group(2)))
        position = match.end()
    if position != len(cleaned):
        raise ValueError(f"invalid duration: {text!r}")

    units = [unit for _, unit in parts]
    if len(set(units)) != len(units):
        raise ValueError(f"repeated unit in duration: {text!r}")

    return sum(value * _FACTORS[unit] for value, unit in parts)
