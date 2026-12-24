#!/usr/bin/env python3
"""Parse data/batch_*.psv files and write normalized records to out/records.jsonl."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"

HEADER_RE = re.compile(r"^id\s*\|\s*name\s*\|\s*note\s*\|\s*amount\s*\|\s*tags$")
AMOUNT_RE = re.compile(r"^(-?)\$?(\d{1,3}(?:,\d{3})+|\d+)\.(\d{2})$")


def parse_record(text):
    """Parse one logical pipe-delimited record.

    Returns None when a quoted field is still open at the end of the text.
    """
    fields = []
    chars = []
    i = 0
    n = len(text)
    in_quote = False
    quoted = False
    before_value = True
    after_quote = False

    while i < n:
        c = text[i]
        if in_quote:
            if c == '"':
                if i + 1 < n and text[i + 1] == '"':
                    chars.append('"')
                    i += 2
                else:
                    in_quote = False
                    after_quote = True
                    i += 1
            else:
                chars.append(c)
                i += 1
        elif after_quote:
            if c == "|":
                fields.append("".join(chars))
                chars = []
                quoted = False
                before_value = True
                after_quote = False
                i += 1
            elif c.isspace():
                i += 1
            else:
                chars.append(c)
                i += 1
        elif before_value:
            if c == "|":
                fields.append("")
                i += 1
            elif c.isspace():
                i += 1
            elif c == '"':
                in_quote = True
                quoted = True
                before_value = False
                i += 1
            else:
                before_value = False
                chars.append(c)
                i += 1
        else:
            if c == "|":
                fields.append("".join(chars).strip())
                chars = []
                quoted = False
                before_value = True
                i += 1
            else:
                chars.append(c)
                i += 1

    if in_quote:
        return None

    if after_quote:
        fields.append("".join(chars))
    elif before_value:
        fields.append("")
    else:
        fields.append("".join(chars).strip())
    return fields


def iter_records(path):
    with path.open("r", encoding="utf-8", newline=None) as handle:
        text = handle.read()

    if text.startswith("\ufeff"):
        text = text[1:]

    lines = text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if (
            not stripped
            or line.lstrip().startswith("#")
            or HEADER_RE.match(stripped)
        ):
            i += 1
            continue

        logical = line
        fields = parse_record(logical)
        while fields is None:
            i += 1
            if i >= len(lines):
                raise ValueError(f"Unterminated quoted field in {path}")
            logical += "\n" + lines[i]
            fields = parse_record(logical)

        yield fields
        i += 1


def parse_amount(value):
    match = AMOUNT_RE.fullmatch(value.strip())
    if not match:
        raise ValueError(f"Invalid amount: {value!r}")
    sign = -1 if match.group(1) == "-" else 1
    whole = int(match.group(2).replace(",", ""))
    fractional = int(match.group(3))
    return sign * (whole * 100 + fractional)


def parse_tags(value):
    tags = {tag.strip() for tag in value.split(",")}
    tags.discard("")
    return sorted(tags)


def record_from_fields(fields):
    if len(fields) >= 5:
        record_id, name, note, amount, tags = fields[:5]
    elif len(fields) == 4:
        # Support a genuinely omitted note column: id | name | amount | tags.
        try:
            parse_amount(fields[2])
        except ValueError:
            record_id, name, note, amount, tags = fields[0], fields[1], fields[2], fields[3], ""
        else:
            record_id, name, note, amount, tags = fields[0], fields[1], "", fields[2], fields[3]
    else:
        padded = fields + [""] * (5 - len(fields))
        record_id, name, note, amount, tags = padded[:5]

    return {
        "id": record_id,
        "name": name,
        "note": note,
        "amount_cents": parse_amount(amount),
        "tags": parse_tags(tags),
    }


def main():
    records = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        for fields in iter_records(path):
            record = record_from_fields(fields)
            records[record["id"]] = record

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as handle:
        for record_id in sorted(records):
            handle.write(json.dumps(records[record_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
