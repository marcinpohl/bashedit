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
    compact = "".join(text.split()).lower()
    if not compact:
        raise ValueError("empty duration")

    units = {"h": 3600, "m": 60, "s": 1}
    total = 0
    seen = set()
    index = 0
    while index < len(compact):
        start = index
        while index < len(compact) and compact[index].isdigit():
            index += 1
        if index == start or index == len(compact):
            raise ValueError(f"invalid duration: {text!r}")
        unit = compact[index]
        index += 1
        if unit not in units:
            raise ValueError(f"unknown unit {unit!r} in duration")
        if unit in seen:
            raise ValueError(f"repeated unit {unit!r} in duration")
        seen.add(unit)
        total += int(compact[start : index - 1]) * units[unit]
    return total
