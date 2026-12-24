#!/usr/bin/env python3
"""Migrate pipe-separated batch files into out/records.jsonl."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER_RE = re.compile(
    r"^\s*id\s*\|\s*name\s*\|\s*note\s*\|\s*amount\s*\|\s*tags\s*$"
)
AMOUNT_RE = re.compile(r"^(-?)\$?(\d[\d,]*)\.(\d{2})$")


def split_fields(record):
    """Split a logical record on pipes outside double-quoted fields."""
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
        elif ch == "|" and not in_quote:
            fields.append("".join(current))
            current = []
        else:
            current.append(ch)
        i += 1
    fields.append("".join(current))
    return fields


def decode_field(raw):
    stripped = raw.strip()
    if len(stripped) >= 2 and stripped[0] == '"' and stripped[-1] == '"':
        return stripped[1:-1].replace('""', '"')
    return stripped


def parse_amount(text):
    match = AMOUNT_RE.match(text.strip())
    if not match:
        raise ValueError(f"invalid amount: {text!r}")
    sign, whole, frac = match.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac)
    return -cents if sign == "-" else cents


def parse_tags(text):
    tags = {part.strip() for part in text.split(",") if part.strip()}
    return sorted(tags)


def parse_record(record):
    fields = [decode_field(f) for f in split_fields(record)]
    fields += [""] * (5 - len(fields))
    rec_id, name, note, amount, tags = fields[:5]
    return {
        "id": rec_id,
        "name": name,
        "note": note,
        "amount_cents": parse_amount(amount),
        "tags": parse_tags(tags),
    }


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
        if not stripped or stripped.startswith("#") or HEADER_RE.match(line):
            i += 1
            continue

        # Accumulate physical lines until quotes are balanced.
        parts = [line]
        in_quote = line.count('"') % 2 == 1
        i += 1
        while in_quote and i < len(lines):
            parts.append(lines[i])
            in_quote = in_quote != (lines[i].count('"') % 2 == 1)
            i += 1
        record = "\n".join(parts)
        if record.strip():
            records.append(parse_record(record))
    return records


def main():
    out_dir = ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)

    by_id = {}
    for path in sorted((ROOT / "data").glob("batch_*.psv")):
        for record in parse_file(path):
            by_id[record["id"]] = record

    output_path = out_dir / "records.jsonl"
    with output_path.open("w", encoding="utf-8", newline="\n") as fh:
        for rec_id in sorted(by_id):
            fh.write(json.dumps(by_id[rec_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
