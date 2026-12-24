"""Duration formatting helpers."""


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

    multipliers = {"h": 3600, "m": 60, "s": 1}
    seen = set()
    total = 0
    pos = 0
    length = len(cleaned)

    while pos < length:
        start = pos
        while pos < length and cleaned[pos].isdigit():
            pos += 1
        if pos == start or pos == length:
            raise ValueError(f"invalid duration: {text!r}")
        value = int(cleaned[start:pos])
        unit = cleaned[pos]
        pos += 1
        if unit not in multipliers or unit in seen:
            raise ValueError(f"invalid duration: {text!r}")
        seen.add(unit)
        total += value * multipliers[unit]

    return total
