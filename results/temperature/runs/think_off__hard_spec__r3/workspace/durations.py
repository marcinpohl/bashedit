"""Duration formatting helpers."""


def parse_duration(text):
    """Parse a duration into seconds.

    Accepts concatenated integer units ``h``, ``m``, and ``s`` (for example
    ``1h30m``, ``2m``, ``45s``, or ``1h2m3s``). Units are case-insensitive and
    whitespace is ignored. Seconds may exceed 59. Empty input, text without a
    unit, unknown units, and repeated units raise ValueError.
    """
    if not isinstance(text, str):
        raise ValueError("duration must be a string")
    compact = "".join(text.split())
    if not compact:
        raise ValueError("empty duration")
    multipliers = {"h": 3600, "m": 60, "s": 1}
    seen = set()
    total = 0
    i = 0
    while i < len(compact):
        start = i
        while i < len(compact) and compact[i].isdigit():
            i += 1
        if i == start:
            raise ValueError(f"invalid duration {text!r}")
        value = int(compact[start:i])
        if i == len(compact):
            raise ValueError(f"missing unit in {text!r}")
        unit = compact[i].lower()
        i += 1
        if unit not in multipliers:
            raise ValueError(f"unknown unit {unit!r}")
        if unit in seen:
            raise ValueError(f"repeated unit {unit!r}")
        seen.add(unit)
        total += value * multipliers[unit]
    return total
