#!/usr/bin/env python3
"""Migrate PSV batch files into sorted JSONL records."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"

HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-)?\$?([0-9][0-9,]*)\.([0-9]{2})$")


def update_quote_state(line, in_quotes):
    i = 0
    n = len(line)
    while i < n:
        if line[i] == '"':
            if in_quotes and i + 1 < n and line[i + 1] == '"':
                i += 2
                continue
            in_quotes = not in_quotes
        i += 1
    return in_quotes


def split_fields(record):
    fields = []
    current = []
    in_quotes = False
    i = 0
    n = len(record)
    while i < n:
        ch = record[i]
        if ch == '"':
            if in_quotes and i + 1 < n and record[i + 1] == '"':
                current.append('""')
                i += 2
                continue
            in_quotes = not in_quotes
            current.append(ch)
        elif ch == "|" and not in_quotes:
            fields.append("".join(current))
            current = []
        else:
            current.append(ch)
        i += 1
    fields.append("".join(current))
    return fields


def decode_field(raw):
    s = raw.strip()
    if not s:
        return ""
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1].replace('""', '"')
    return s


def parse_amount(value):
    s = value.strip()
    m = AMOUNT_RE.match(s)
    if not m:
        raise ValueError(f"Invalid amount: {value!r}")
    sign = -1 if m.group(1) else 1
    whole = int(m.group(2).replace(",", ""))
    cents = int(m.group(3))
    return sign * (whole * 100 + cents)


def parse_tags(value):
    return sorted({tag.strip() for tag in value.split(",") if tag.strip()})


def iter_logical_records(text):
    lines = text.split("\n")
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        stripped = line.lstrip()
        if stripped.startswith("#"):
            i += 1
            continue
        if line.strip() == HEADER:
            i += 1
            continue

        record_lines = [line]
        in_quotes = update_quote_state(line, False)
        i += 1
        while in_quotes and i < n:
            next_line = lines[i]
            record_lines.append(next_line)
            in_quotes = update_quote_state(next_line, True)
            i += 1
        yield "\n".join(record_lines)


def load_text(path):
    data = path.read_bytes().decode("utf-8")
    if data.startswith("\ufeff"):
        data = data[1:]
    return data.replace("\r\n", "\n").replace("\r", "\n")


def main():
    records = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv")):
        text = load_text(path)
        for record in iter_logical_records(text):
            fields = split_fields(record)
            fields = [decode_field(f) for f in fields]
            fields += [""] * (5 - len(fields))
            rec_id, name, note, amount_raw, tags_raw = fields[:5]
            record = {
                "id": rec_id,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount_raw),
                "tags": parse_tags(tags_raw),
            }
            records[rec_id] = record

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for rec_id in sorted(records):
            fh.write(json.dumps(records[rec_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
