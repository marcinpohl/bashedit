#!/usr/bin/env python3
"""Migrate PSV batch files into out/records.jsonl."""

import json
from pathlib import Path

HEADER = "id | name | note | amount | tags"


def parse_amount_cents(value: str) -> int:
    value = value.strip()
    sign = 1
    if value.startswith("-"):
        sign = -1
        value = value[1:]
    if value.startswith("$"):
        value = value[1:]
    if not value:
        raise ValueError("empty amount")
    whole, sep, frac = value.partition(".")
    if not sep or len(frac) != 2 or not frac.isdigit():
        raise ValueError(f"invalid amount: {value!r}")
    whole = whole.replace(",", "")
    if not whole.isdigit():
        raise ValueError(f"invalid amount: {value!r}")
    return sign * (int(whole) * 100 + int(frac))


def parse_tags(value: str) -> list[str]:
    tags = [tag.strip() for tag in value.split(",")]
    return sorted({tag for tag in tags if tag})


def parse_fields_from(pos: int, text: str):
    """Parse one logical record starting at pos; return (fields, next_pos)."""
    n = len(text)
    fields: list[str] = []

    while len(fields) < 5:
        # Skip leading whitespace of the field.
        while pos < n and text[pos] in " \t":
            pos += 1

        if pos < n and text[pos] == '"':
            # Quoted field.
            pos += 1
            chars: list[str] = []
            while pos < n:
                ch = text[pos]
                if ch == '"':
                    if pos + 1 < n and text[pos + 1] == '"':
                        chars.append('"')
                        pos += 2
                        continue
                    pos += 1
                    break
                chars.append(ch)
                pos += 1
            value = "".join(chars)
            # Skip trailing whitespace before separator/newline.
            while pos < n and text[pos] in " \t":
                pos += 1
            if pos < n and text[pos] == "|":
                pos += 1
            elif pos < n and text[pos] == "\n":
                pass
            fields.append(value)
            if pos >= n or text[pos] == "\n":
                break
        else:
            start = pos
            while pos < n and text[pos] not in "|\n":
                pos += 1
            value = text[start:pos].strip()
            fields.append(value)
            if pos < n and text[pos] == "|":
                pos += 1
            elif pos < n and text[pos] == "\n":
                break

    # Consume remainder to end of logical record (newline outside quotes).
    while pos < n and text[pos] != "\n":
        pos += 1
    if pos < n and text[pos] == "\n":
        pos += 1

    while len(fields) < 5:
        fields.append("")
    return fields, pos


def parse_file(path: Path):
    text = path.read_text(encoding="utf-8-sig")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    n = len(text)
    pos = 0
    records = []

    while pos < n:
        line_end = text.find("\n", pos)
        if line_end == -1:
            line_end = n
        line = text[pos:line_end]
        stripped = line.strip()

        if not stripped or line.lstrip().startswith("#") or stripped == HEADER:
            pos = line_end + 1 if line_end < n else n
            continue

        fields, next_pos = parse_fields_from(pos, text)
        if next_pos <= pos:
            # Safety against infinite loops on malformed input.
            next_pos = line_end + 1 if line_end < n else n
        pos = next_pos

        record_id, name, note, amount, tags = fields
        records.append(
            {
                "id": record_id,
                "name": name,
                "note": note,
                "amount_cents": parse_amount_cents(amount),
                "tags": parse_tags(tags),
            }
        )

    return records


def main():
    root = Path(__file__).resolve().parent.parent
    data_dir = root / "data"
    out_path = root / "out" / "records.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    by_id = {}
    for path in sorted(data_dir.glob("batch_*.psv"), key=lambda p: p.name):
        for record in parse_file(path):
            by_id[record["id"]] = record

    with out_path.open("w", encoding="utf-8", newline="\n") as fh:
        for record_id in sorted(by_id):
            fh.write(json.dumps(by_id[record_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
