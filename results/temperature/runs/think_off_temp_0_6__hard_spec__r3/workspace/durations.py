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

    cleaned = "".join(text.split())
    if not cleaned:
        raise ValueError("empty duration")

    units = {"h": 3600, "m": 60, "s": 1}
    seen = set()
    total = 0
    i = 0
    n = len(cleaned)

    while i < n:
        start = i
        while i < n and cleaned[i].isdigit():
            i += 1
        if i == start:
            raise ValueError(f"invalid duration: {text!r}")

        amount = int(cleaned[start:i])
        if i >= n:
            raise ValueError(f"missing unit in duration: {text!r}")

        unit = cleaned[i].lower()
        if unit not in units:
            raise ValueError(f"unknown unit {cleaned[i]!r} in duration: {text!r}")
        if unit in seen:
            raise ValueError(f"repeated unit {unit!r} in duration: {text!r}")

        seen.add(unit)
        total += amount * units[unit]
        i += 1

    return total
