#!/usr/bin/env python3
"""Migrate pipe-separated batch files into out/records.jsonl."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"

HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?(\d{1,3}(?:,\d{3})*|\d+)\.(\d{2})$")


def split_fields(line):
    """Split a line on pipes outside double-quoted values."""
    fields = []
    buf = []
    in_quotes = False
    for ch in line:
        if ch == '"':
            in_quotes = not in_quotes
            buf.append(ch)
        elif ch == "|" and not in_quotes:
            fields.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    fields.append("".join(buf))
    return fields


def clean_field(raw):
    value = raw.strip()
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        value = value[1:-1].replace('""', '"')
    return value


def parse_amount(raw):
    value = raw.strip()
    match = AMOUNT_RE.match(value)
    if not match:
        raise ValueError(f"invalid amount: {raw!r}")
    sign, digits, decimals = match.groups()
    whole = int(digits.replace(",", ""))
    cents = whole * 100 + int(decimals)
    return -cents if sign == "-" else cents


def parse_tags(raw):
    value = raw.strip()
    if not value:
        return []
    tags = {part.strip() for part in value.split(",")}
    tags.discard("")
    return sorted(tags)


def parse_row(line):
    fields = split_fields(line)
    fields += [""] * (5 - len(fields))
    record_id = clean_field(fields[0])
    name = clean_field(fields[1])
    note = clean_field(fields[2])
    amount_cents = parse_amount(fields[3])
    tags = parse_tags(clean_field(fields[4]))
    return {
        "id": record_id,
        "name": name,
        "note": note,
        "amount_cents": amount_cents,
        "tags": tags,
    }


def main():
    records = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv")):
        with path.open(encoding="utf-8") as handle:
            for raw_line in handle:
                line = raw_line.rstrip("\r\n")
                stripped = line.strip()
                if not stripped or stripped.startswith("#") or stripped == HEADER:
                    continue
                record = parse_row(line)
                records[record["id"]] = record

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as out:
        for record_id in sorted(records):
            out.write(json.dumps(records[record_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
