"""Duration formatting helpers."""

import re

_UNIT_SECONDS = {"h": 3600, "m": 60, "s": 1}
_PATTERN = re.compile(r"(?:(\d+)([hms]))+", re.IGNORECASE)


def parse_duration(text):
    """Parse a duration into seconds.

    Accepts concatenated integer units ``h``, ``m``, and ``s`` (for example
    ``1h30m``, ``2m``, ``45s``, or ``1h2m3s``). Units are case-insensitive and
    whitespace is ignored. Seconds may exceed 59. Empty input, text without a
    unit, unknown units, and repeated units raise ValueError.
    """
    compact = "".join(text.split())
    if not compact or not _PATTERN.fullmatch(compact):
        raise ValueError(f"invalid duration: {text!r}")

    total = 0
    seen = set()
    for amount, unit in re.findall(r"(\d+)([hms])", compact, re.IGNORECASE):
        unit = unit.lower()
        if unit in seen:
            raise ValueError(f"repeated unit {unit!r} in duration: {text!r}")
        seen.add(unit)
        total += int(amount) * _UNIT_SECONDS[unit]
    return total
