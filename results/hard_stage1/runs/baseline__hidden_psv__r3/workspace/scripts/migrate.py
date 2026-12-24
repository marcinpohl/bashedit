#!/usr/bin/env python3
"""Parse data/batch_*.psv into out/records.jsonl."""

import json
import re
from pathlib import Path

HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?([\d,]+)\.(\d{2})$")


def parse_amount(raw):
    s = raw.strip()
    m = AMOUNT_RE.match(s)
    if not m:
        raise ValueError(f"invalid amount: {raw!r}")
    sign, whole, frac = m.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac)
    return -cents if sign == "-" else cents


def parse_tags(raw):
    tags = {part.strip() for part in raw.split(",") if part.strip()}
    return sorted(tags)


def parse_quoted(text, i):
    """Parse a double-quoted field starting at text[i] == '"'."""
    i += 1  # opening quote
    chars = []
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            if i + 1 < n and text[i + 1] == '"':
                chars.append('"')
                i += 2
            else:
                i += 1
                break
        else:
            chars.append(ch)
            i += 1
    # Trim whitespace outside closing quote (spaces/tabs only, not newline).
    while i < n and text[i] in " \t":
        i += 1
    return "".join(chars), i


def parse_unquoted(text, i):
    n = len(text)
    start = i
    while i < n and text[i] not in "|\n":
        i += 1
    return text[start:i].strip(), i


def parse_record(text, i):
    """Parse one logical record starting at i. Returns fields, next position."""
    fields = []
    n = len(text)
    while True:
        # Skip leading spaces/tabs before a field; newline means empty final field.
        while i < n and text[i] in " \t":
            i += 1
        if i < n and text[i] == '"':
            value, i = parse_quoted(text, i)
        else:
            value, i = parse_unquoted(text, i)
        fields.append(value)

        if i < n and text[i] == "|":
            i += 1
            continue
        if i < n and text[i] == "\n":
            i += 1
        break
    return fields, i


def iter_records(path):
    text = path.read_text(encoding="utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n")
    n = len(text)
    i = 0
    while i < n:
        end = text.find("\n", i)
        if end == -1:
            end = n
        line = text[i:end]
        stripped = line.strip()
        if (
            stripped == ""
            or line.lstrip().startswith("#")
            or stripped == HEADER
        ):
            i = end + 1 if end < n else n
            continue
        fields, i = parse_record(text, i)
        while len(fields) < 5:
            fields.append("")
        yield fields


def main():
    root = Path(__file__).resolve().parent.parent
    data_dir = root / "data"
    out_path = root / "out" / "records.jsonl"

    records = {}
    for path in sorted(data_dir.glob("batch_*.psv"), key=lambda p: p.name):
        for fields in iter_records(path):
            rec_id, name, note, amount, tags = fields[:5]
            records[rec_id] = {
                "id": rec_id,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="\n") as fh:
        for rec_id in sorted(records):
            fh.write(json.dumps(records[rec_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
