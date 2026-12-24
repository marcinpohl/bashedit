#!/usr/bin/env python3
"""Migrate pipe-separated batch files into out/records.jsonl."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^-?\$?\d[\d,]*\.\d{2}$")


def read_logical_records(text):
    """Split text into logical records, honoring multiline quoted values."""
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    records = []
    buf = []
    in_quotes = False
    for line in text.split("\n"):
        if not in_quotes:
            if not line.strip():
                continue
            if line.lstrip().startswith("#"):
                continue
            if line.strip() == HEADER:
                continue
        else:
            buf.append("\n")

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
            else:
                buf.append(ch)
            i += 1

        if not in_quotes:
            records.append("".join(buf))
            buf = []
    if buf:
        records.append("".join(buf))
    return records


def split_fields(record):
    """Split a logical record on pipes outside double quotes."""
    fields = []
    buf = []
    in_quotes = False
    i = 0
    n = len(record)
    while i < n:
        ch = record[i]
        if ch == '"':
            if in_quotes and i + 1 < n and record[i + 1] == '"':
                buf.append('""')
                i += 2
                continue
            in_quotes = not in_quotes
            buf.append(ch)
        elif ch == "|" and not in_quotes:
            fields.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    fields.append("".join(buf))
    return fields


def parse_field(raw):
    s = raw.strip()
    if len(s) >= 2 and s.startswith('"') and s.endswith('"'):
        return s[1:-1].replace('""', '"')
    return s


def parse_amount(raw):
    s = raw.strip()
    if not AMOUNT_RE.match(s):
        raise ValueError(f"invalid amount: {raw!r}")
    negative = s.startswith("-")
    if negative:
        s = s[1:]
    if s.startswith("$"):
        s = s[1:]
    s = s.replace(",", "")
    dollars, cents = s.split(".")
    value = int(dollars) * 100 + int(cents)
    return -value if negative else value


def parse_record(record):
    fields = split_fields(record)
    if len(fields) != 5:
        raise ValueError(f"expected 5 fields, got {len(fields)}: {record!r}")
    id_, name, note, amount, tags = (parse_field(f) for f in fields)
    tag_list = sorted({tag.strip() for tag in tags.split(",") if tag.strip()})
    return {
        "id": id_,
        "name": name,
        "note": note,
        "amount_cents": parse_amount(amount),
        "tags": tag_list,
    }


def main():
    records = {}
    data_dir = ROOT / "data"
    files = sorted(data_dir.glob("batch_*.psv"), key=lambda p: p.name)
    for path in files:
        text = path.read_text(encoding="utf-8")
        for record in read_logical_records(text):
            if not record.strip():
                continue
            if record.lstrip().startswith("#"):
                continue
            if record.strip() == HEADER:
                continue
            parsed = parse_record(record)
            records[parsed["id"]] = parsed

    out_dir = ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "records.jsonl"
    with out_path.open("w", encoding="utf-8", newline="\n") as fh:
        for rid in sorted(records):
            fh.write(json.dumps(records[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
