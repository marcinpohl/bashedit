#!/usr/bin/env python3
"""Parse data/batch_*.psv into out/records.jsonl."""

import glob
import json
import os
import re


HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?([0-9,]+)\.([0-9]{2})$")


def read_logical_records(text):
    """Yield logical record strings, skipping blanks/comments/header outside quotes."""
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped == HEADER:
            i += 1
            continue

        # Start a logical record; scan physical lines until quotes balance.
        parts = []
        in_quote = False
        while i < len(lines):
            line = lines[i]
            parts.append(line)
            # Scan this physical line for quote state changes.
            j = 0
            n = len(line)
            while j < n:
                ch = line[j]
                if in_quote:
                    if ch == '"':
                        if j + 1 < n and line[j + 1] == '"':
                            j += 2
                            continue
                        in_quote = False
                else:
                    if ch == '"':
                        in_quote = True
                j += 1
            i += 1
            if not in_quote:
                break

        yield "\n".join(parts)


def split_fields(record):
    fields = []
    buf = []
    in_quote = False
    i = 0
    n = len(record)
    while i < n:
        ch = record[i]
        if in_quote:
            if ch == '"':
                if i + 1 < n and record[i + 1] == '"':
                    buf.append('""')
                    i += 2
                    continue
                in_quote = False
                buf.append(ch)
            else:
                buf.append(ch)
        else:
            if ch == '"':
                in_quote = True
                buf.append(ch)
            elif ch == "|":
                fields.append("".join(buf))
                buf = []
            else:
                buf.append(ch)
        i += 1
    fields.append("".join(buf))
    return fields


def parse_field(raw):
    value = raw.strip()
    if len(value) >= 2 and value.startswith('"') and value.endswith('"'):
        return value[1:-1].replace('""', '"')
    return value


def parse_amount(raw):
    value = raw.strip()
    m = AMOUNT_RE.match(value)
    if not m:
        raise ValueError("invalid amount: {!r}".format(raw))
    sign, whole, frac = m.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac)
    return -cents if sign == "-" else cents


def parse_tags(raw):
    value = raw.strip()
    if not value:
        return []
    tags = {part.strip() for part in value.split(",") if part.strip()}
    return sorted(tags)


def main():
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    records = {}
    pattern = os.path.join(base, "data", "batch_*.psv")
    for path in sorted(glob.glob(pattern), key=lambda p: os.path.basename(p)):
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        if text.startswith("\ufeff"):
            text = text[1:]
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        for record in read_logical_records(text):
            fields = [parse_field(f) for f in split_fields(record)]
            while len(fields) < 5:
                fields.append("")
            rec_id, name, note, amount_raw, tags_raw = fields[:5]
            records[rec_id] = {
                "id": rec_id,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount_raw),
                "tags": parse_tags(tags_raw),
            }

    out_dir = os.path.join(base, "out")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "records.jsonl")
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        for rec_id in sorted(records):
            f.write(json.dumps(records[rec_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
