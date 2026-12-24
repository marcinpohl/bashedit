#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"

HEADER_FIELDS = ["id", "name", "note", "amount", "tags"]
AMOUNT_RE = re.compile(r"^(-)?\$?(\d{1,3}(?:,\d{3})*|\d+)(\.\d{2})$")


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
    value = raw.strip()
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        inner = value[1:-1]
        return inner.replace('""', '"')
    return value


def parse_amount(raw):
    value = raw.strip()
    match = AMOUNT_RE.match(value)
    if not match:
        raise ValueError(f"Invalid amount: {raw!r}")
    sign = -1 if match.group(1) else 1
    whole = match.group(2).replace(",", "")
    cents = int(whole) * 100 + int(match.group(3)[1:])
    return sign * cents


def parse_tags(raw):
    value = raw.strip()
    if not value:
        return []
    tags = {part.strip() for part in value.split(",") if part.strip()}
    return sorted(tags)


def parse_line(line):
    raw_fields = split_fields(line)
    if len(raw_fields) != 5:
        raise ValueError(f"Expected 5 fields, got {len(raw_fields)}: {line!r}")
    fields = [parse_field(field) for field in raw_fields]
    if fields == HEADER_FIELDS:
        return None
    record_id, name, note, amount, tags = fields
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
        text = path.read_text(encoding="utf-8")
        if text.startswith("\ufeff"):
            text = text[1:]
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        for line in text.split("\n"):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            record = parse_line(line)
            if record is None:
                continue
            records[record["id"]] = record

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for record_id in sorted(records):
            fh.write(json.dumps(records[record_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
