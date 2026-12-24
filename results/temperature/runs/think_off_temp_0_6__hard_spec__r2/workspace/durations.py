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

    cleaned = "".join(text.split()).lower()
    if not cleaned:
        raise ValueError("empty duration")

    unit_seconds = {"h": 3600, "m": 60, "s": 1}
    seen = set()
    total = 0
    index = 0

    while index < len(cleaned):
        start = index
        while index < len(cleaned) and cleaned[index].isdigit():
            index += 1
        if start == index:
            raise ValueError(f"missing number in duration: {text!r}")

        if index >= len(cleaned):
            raise ValueError(f"missing unit in duration: {text!r}")

        unit = cleaned[index]
        if unit not in unit_seconds:
            raise ValueError(f"unknown unit {unit!r} in duration: {text!r}")
        if unit in seen:
            raise ValueError(f"repeated unit {unit!r} in duration: {text!r}")
        seen.add(unit)

        total += int(cleaned[start:index]) * unit_seconds[unit]
        index += 1

    return total
