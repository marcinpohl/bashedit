#!/usr/bin/env python3
"""Parse data/batch_*.psv files into out/records.jsonl."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-)?\$?([0-9,]+)\.([0-9]{2})$")


def is_ignorable(line):
    stripped = line.strip()
    return not stripped or stripped.startswith("#") or stripped == HEADER


def split_fields(record):
    fields = []
    current = []
    in_quote = False
    i = 0
    n = len(record)
    while i < n:
        ch = record[i]
        if ch == '"':
            if in_quote and i + 1 < n and record[i + 1] == '"':
                current.append('""')
                i += 2
                continue
            in_quote = not in_quote
            current.append(ch)
            i += 1
            continue
        if ch == "|" and not in_quote:
            fields.append("".join(current))
            current = []
            i += 1
            continue
        current.append(ch)
        i += 1
    fields.append("".join(current))
    return fields


def decode_field(segment):
    s = segment.strip()
    if len(s) >= 2 and s.startswith('"') and s.endswith('"'):
        return s[1:-1].replace('""', '"')
    return s


def parse_amount(value):
    s = value.strip()
    m = AMOUNT_RE.match(s)
    if not m:
        raise ValueError(f"invalid amount: {value!r}")
    sign, whole, frac = m.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac)
    return -cents if sign else cents


def parse_tags(value):
    tags = set()
    for part in value.split(","):
        tag = part.strip()
        if tag:
            tags.add(tag)
    return sorted(tags)


def iter_records(path):
    raw = path.read_bytes().decode("utf-8")
    if raw.startswith("\ufeff"):
        raw = raw[1:]
    raw = raw.replace("\r\n", "\n").replace("\r", "\n")
    lines = raw.split("\n")
    i = 0
    n = len(lines)
    while i < n:
        # Skip blank, comment, and header lines outside of quotes.
        if is_ignorable(lines[i]):
            i += 1
            continue
        parts = []
        line = lines[i]
        i += 1
        parts.append(line)
        quote_count = line.count('"')
        while quote_count % 2 == 1 and i < n:
            line = lines[i]
            i += 1
            parts.append(line)
            quote_count += line.count('"')
        yield "\n".join(parts)


def parse_record(record):
    fields = [decode_field(f) for f in split_fields(record)]
    if len(fields) != 5:
        raise ValueError(f"expected 5 fields, got {len(fields)}: {record!r}")
    rid, name, note, amount, tags = fields
    return {
        "id": rid,
        "name": name,
        "note": note,
        "amount_cents": parse_amount(amount),
        "tags": parse_tags(tags),
    }


def main():
    records = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv")):
        for record in iter_records(path):
            parsed = parse_record(record)
            records[parsed["id"]] = parsed
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as out:
        for rid in sorted(records):
            out.write(json.dumps(records[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
