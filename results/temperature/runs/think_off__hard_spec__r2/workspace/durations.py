"""Duration formatting helpers."""


def parse_duration(text):
    """Parse a duration into seconds.

    Accepts concatenated integer units ``h``, ``m``, and ``s`` (for example
    ``1h30m``, ``2m``, ``45s``, or ``1h2m3s``). Units are case-insensitive and
    whitespace is ignored. Seconds may exceed 59. Empty input, text without a
    unit, unknown units, and repeated units raise ValueError.
    """
    if not text:
        raise ValueError("empty duration")
    cleaned = "".join(text.split()).lower()
    if not cleaned:
        raise ValueError("empty duration")
    multipliers = {"h": 3600, "m": 60, "s": 1}
    total = 0
    seen = set()
    number = ""
    for ch in cleaned:
        if ch.isdigit():
            number += ch
        elif ch in multipliers:
            if not number:
                raise ValueError(f"missing number before unit {ch!r}")
            if ch in seen:
                raise ValueError(f"repeated unit {ch!r}")
            seen.add(ch)
            total += int(number) * multipliers[ch]
            number = ""
        else:
            raise ValueError(f"unknown unit {ch!r}")
    if number:
        raise ValueError("missing unit")
    return total
