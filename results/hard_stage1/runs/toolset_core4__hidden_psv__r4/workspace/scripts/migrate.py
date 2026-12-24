#!/usr/bin/env python3
"""Migrate pipe-separated batch files into a JSONL records file."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-)?\$?((?:\d{1,3}(?:,\d{3})*)|\d+)\.(\d{2})$")


def normalize_text(text):
    if text.startswith("\ufeff"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def skip_ignorable_lines(text, pos):
    """Skip blank, comment, and header physical lines at line boundaries."""
    length = len(text)
    while pos < length:
        newline = text.find("\n", pos)
        end = length if newline == -1 else newline
        line = text[pos:end]
        stripped = line.strip()
        if stripped == "" or line.lstrip().startswith("#") or stripped == HEADER:
            pos = length if newline == -1 else newline + 1
            continue
        break
    return pos


def parse_quoted_field(text, pos):
    """Parse a quoted field starting at the opening quote."""
    length = len(text)
    pos += 1  # consume opening quote
    chars = []
    while pos < length:
        ch = text[pos]
        if ch == '"':
            if pos + 1 < length and text[pos + 1] == '"':
                chars.append('"')
                pos += 2
                continue
            pos += 1  # closing quote
            break
        chars.append(ch)
        pos += 1

    # Skip whitespace outside the quotes up to the delimiter.
    while pos < length and text[pos] in " \t":
        pos += 1
    return "".join(chars), pos


def parse_unquoted_field(text, pos):
    length = len(text)
    start = pos
    while pos < length and text[pos] not in "|\n":
        pos += 1
    return text[start:pos].strip(), pos


def parse_record(text, pos):
    """Parse one logical record starting at pos; return (fields, new_pos)."""
    length = len(text)
    fields = []
    while len(fields) < 5:
        # Skip leading horizontal whitespace before a field.
        while pos < length and text[pos] in " \t":
            pos += 1
        if pos < length and text[pos] == '"':
            value, pos = parse_quoted_field(text, pos)
        else:
            value, pos = parse_unquoted_field(text, pos)
        fields.append(value)

        if len(fields) == 5:
            # Consume rest of physical line (only whitespace expected).
            while pos < length and text[pos] not in "\n":
                pos += 1
            break

        if pos < length and text[pos] == "|":
            pos += 1
            continue
        # Missing trailing fields: pad with empty strings.
        while len(fields) < 5:
            fields.append("")
        break

    if pos < length and text[pos] == "\n":
        pos += 1
    return fields, pos


def parse_amount(value):
    value = value.strip()
    match = AMOUNT_RE.fullmatch(value)
    if not match:
        raise ValueError(f"invalid amount: {value!r}")
    sign, digits, cents = match.groups()
    digits = digits.replace(",", "")
    total = int(digits) * 100 + int(cents)
    return -total if sign else total


def parse_tags(value):
    if value.strip() == "":
        return []
    return sorted({tag.strip() for tag in value.split(",") if tag.strip() != ""})


def parse_file(path):
    text = normalize_text(path.read_text(encoding="utf-8"))
    records = []
    pos = 0
    length = len(text)
    while pos < length:
        pos = skip_ignorable_lines(text, pos)
        if pos >= length:
            break
        fields, pos = parse_record(text, pos)
        record_id, name, note, amount, tags = fields
        records.append(
            {
                "id": record_id,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }
        )
    return records


def main():
    data_dir = ROOT / "data"
    output_path = ROOT / "out" / "records.jsonl"

    by_id = {}
    for path in sorted(data_dir.glob("batch_*.psv")):
        for record in parse_file(path):
            by_id[record["id"]] = record

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as handle:
        for record_id in sorted(by_id):
            handle.write(json.dumps(by_id[record_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
