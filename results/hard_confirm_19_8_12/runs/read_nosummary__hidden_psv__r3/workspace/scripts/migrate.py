#!/usr/bin/env python3
"""Migrate pipe-delimited batch files into sorted JSONL records."""

import json
import re
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"

HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?([0-9][0-9,]*\.[0-9]{2})$")


def scan_line(line: str, in_quote: bool, at_field_start: bool):
    """Return (in_quote, at_field_start) after scanning a physical line."""
    i = 0
    n = len(line)
    while i < n:
        c = line[i]
        if in_quote:
            if c == '"':
                if i + 1 < n and line[i + 1] == '"':
                    i += 2
                else:
                    in_quote = False
                    i += 1
            else:
                i += 1
        else:
            if at_field_start:
                if c in " \t":
                    i += 1
                    continue
                if c == '"':
                    in_quote = True
                    at_field_start = False
                    i += 1
                    continue
                at_field_start = False
                i += 1
                continue
            if c == "|":
                at_field_start = True
            i += 1
    return in_quote, at_field_start


def logical_records(text: str):
    """Yield raw logical record strings from normalized file text."""
    lines = text.split("\n")
    idx = 0
    total = len(lines)
    while idx < total:
        stripped = lines[idx].strip()
        if not stripped or stripped.startswith("#") or stripped == HEADER:
            idx += 1
            continue

        parts = []
        in_quote = False
        at_field_start = True
        while idx < total:
            line = lines[idx]
            idx += 1
            parts.append(line)
            in_quote, at_field_start = scan_line(line, in_quote, at_field_start)
            if not in_quote:
                break
        yield "\n".join(parts)


def parse_fields(record: str) -> List[str]:
    fields: List[str] = []
    i = 0
    n = len(record)

    while i < n and len(fields) < 5:
        # Skip leading whitespace before a field.
        start = i
        while i < n and record[i] in " \t\r\n":
            i += 1
        if i < n and record[i] == '"':
            i += 1
            buf = []
            while i < n:
                c = record[i]
                if c == '"':
                    if i + 1 < n and record[i + 1] == '"':
                        buf.append('"')
                        i += 2
                    else:
                        i += 1
                        break
                else:
                    buf.append(c)
                    i += 1
            value = "".join(buf)
            # Consume whitespace and the delimiter after the closing quote.
            while i < n and record[i] in " \t\r\n":
                i += 1
            if i < n and record[i] == "|":
                i += 1
            fields.append(value)
        else:
            # Unquoted field: take everything up to the next pipe.
            j = record.find("|", start)
            if j == -1:
                fields.append(record[start:].strip())
                i = n
            else:
                fields.append(record[start:j].strip())
                i = j + 1

    while len(fields) < 5:
        fields.append("")
    return fields


def parse_amount_cents(value: str) -> int:
    m = AMOUNT_RE.match(value.strip())
    if not m:
        raise ValueError(f"invalid amount: {value!r}")
    sign = -1 if m.group(1) == "-" else 1
    number = m.group(2)
    dollars, frac = number.rsplit(".", 1)
    return sign * (int(dollars.replace(",", "")) * 100 + int(frac))


def parse_tags(value: str) -> List[str]:
    if not value.strip():
        return []
    tags = set()
    for part in value.split(","):
        tag = part.strip()
        if tag:
            tags.add(tag)
    return sorted(tags)


def main() -> None:
    records = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        text = path.read_text(encoding="utf-8-sig")
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        for raw in logical_records(text):
            fields = parse_fields(raw)
            rid, name, note, amount, tags = fields
            records[rid] = {
                "id": rid,
                "name": name,
                "note": note,
                "amount_cents": parse_amount_cents(amount),
                "tags": parse_tags(tags),
            }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for rid in sorted(records):
            fh.write(json.dumps(records[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
