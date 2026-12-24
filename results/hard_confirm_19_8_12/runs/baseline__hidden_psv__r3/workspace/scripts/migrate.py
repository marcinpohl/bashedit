#!/usr/bin/env python3
"""Migrate pipe-separated batch files into a JSONL dataset."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER = "id | name | note | amount | tags"

AMOUNT_RE = re.compile(r"^(-?)\$?((?:\d{1,3}(?:,\d{3})+|\d+))\.(\d{2})$")


def normalize_text(text):
    if text.startswith("\ufeff"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def scan_quote_state(line, in_quotes):
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch == '"':
            if in_quotes and i + 1 < n and line[i + 1] == '"':
                i += 2
                continue
            in_quotes = not in_quotes
        i += 1
    return in_quotes


def iter_logical_records(text):
    lines = normalize_text(text).split("\n")
    record_lines = None
    in_quotes = False
    for line in lines:
        if not in_quotes:
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("#"):
                continue
            if stripped == HEADER:
                continue
            record_lines = [line]
        else:
            record_lines.append(line)
        in_quotes = scan_quote_state(line, in_quotes)
        if not in_quotes:
            yield "\n".join(record_lines)
            record_lines = None


def split_fields(line):
    fields = []
    buf = []
    in_quotes = False
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch == '"':
            if in_quotes and i + 1 < n and line[i + 1] == '"':
                buf.append('""')
                i += 2
                continue
            in_quotes = not in_quotes
            buf.append(ch)
            i += 1
            continue
        if ch == "|" and not in_quotes:
            fields.append("".join(buf))
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    fields.append("".join(buf))
    return fields


def parse_field(raw):
    stripped = raw.strip()
    if not stripped:
        return ""
    if stripped.startswith('"'):
        value = []
        i = 1
        n = len(stripped)
        while i < n:
            ch = stripped[i]
            if ch == '"':
                if i + 1 < n and stripped[i + 1] == '"':
                    value.append('"')
                    i += 2
                    continue
                break
            value.append(ch)
            i += 1
        return "".join(value)
    return stripped


def parse_amount(raw):
    text = raw.strip()
    match = AMOUNT_RE.match(text)
    if not match:
        raise ValueError(f"invalid amount: {raw!r}")
    sign, whole, frac = match.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac)
    return -cents if sign == "-" else cents


def parse_tags(raw):
    text = raw.strip()
    if not text:
        return []
    tags = {tag.strip() for tag in text.split(",") if tag.strip()}
    return sorted(tags)


def parse_record(line):
    fields = split_fields(line)
    if len(fields) != 5:
        raise ValueError(f"expected 5 fields, got {len(fields)}: {line!r}")
    id_value, name, note, amount, tags = (parse_field(f) for f in fields)
    if not note:
        note = ""
    return {
        "id": id_value,
        "name": name,
        "note": note,
        "amount_cents": parse_amount(amount),
        "tags": parse_tags(tags),
    }


def main():
    records = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        text = path.read_text(encoding="utf-8")
        for line in iter_logical_records(text):
            record = parse_record(line)
            records[record["id"]] = record
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for record_id in sorted(records):
            fh.write(json.dumps(records[record_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
