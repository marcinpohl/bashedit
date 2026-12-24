#!/usr/bin/env python3
"""Migrate PSV batch files into out/records.jsonl."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"

HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?([0-9][0-9,]*)(?:\.([0-9]{2}))$")


def scan_quote_state(line, in_quote, at_field_start):
    """Update quote parsing state while scanning one physical line."""
    i = 0
    n = len(line)
    while i < n:
        c = line[i]
        if in_quote:
            if c == '"':
                if i + 1 < n and line[i + 1] == '"':
                    i += 2
                    continue
                in_quote = False
        else:
            if c == "|":
                at_field_start = True
            elif at_field_start:
                if c.isspace():
                    pass
                elif c == '"':
                    in_quote = True
                    at_field_start = False
                else:
                    at_field_start = False
        i += 1
    return in_quote, at_field_start


def split_fields(record):
    fields = []
    i = 0
    n = len(record)
    while True:
        while i < n and record[i].isspace() and record[i] != "|":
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
                        continue
                    i += 1
                    break
                buf.append(c)
                i += 1
            value = "".join(buf)
            while i < n and record[i] in " \t":
                i += 1
            fields.append(value)
        else:
            start = i
            while i < n and record[i] != "|":
                i += 1
            fields.append(record[start:i].strip())
        if i < n and record[i] == "|":
            i += 1
            continue
        break
    return fields


def parse_amount(value):
    match = AMOUNT_RE.match(value.strip())
    if not match:
        raise ValueError(f"invalid amount: {value!r}")
    sign, whole, frac = match.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac or "0")
    return -cents if sign == "-" else cents


def parse_tags(value):
    tags = set()
    for part in value.split(","):
        tag = part.strip()
        if tag:
            tags.add(tag)
    return sorted(tags)


def parse_file(path):
    text = path.read_text(encoding="utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")

    records = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped or line.lstrip().startswith("#") or stripped == HEADER:
            i += 1
            continue

        in_quote = False
        at_field_start = True
        record_lines = []
        while i < len(lines):
            line = lines[i]
            record_lines.append(line)
            in_quote, at_field_start = scan_quote_state(
                line, in_quote, at_field_start
            )
            i += 1
            if not in_quote:
                break

        record = "\n".join(record_lines)
        fields = split_fields(record)
        if len(fields) != 5:
            raise ValueError(f"{path}: expected 5 fields, got {len(fields)}")
        rid, name, note, amount, tags = fields
        if not note:
            note = ""
        records.append(
            {
                "id": rid,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }
        )
    return records


def main():
    by_id = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        for record in parse_file(path):
            by_id[record["id"]] = record

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as out:
        for rid in sorted(by_id):
            out.write(json.dumps(by_id[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
