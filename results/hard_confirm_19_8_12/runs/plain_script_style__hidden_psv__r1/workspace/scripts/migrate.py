#!/usr/bin/env python3
"""Migrate data/batch_*.psv files into out/records.jsonl."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER = "id | name | note | amount | tags"


def split_fields(record: str):
    """Split a logical record on pipes outside double quotes."""
    fields = []
    current = []
    in_quotes = False
    i = 0
    n = len(record)
    while i < n:
        ch = record[i]
        if ch == '"':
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


def clean_field(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value.startswith('"') and value.endswith('"'):
        value = value[1:-1].replace('""', '"')
    return value


def parse_amount(text: str) -> int:
    s = text.strip()
    negative = s.startswith("-")
    if negative:
        s = s[1:]
    if s.startswith("$"):
        s = s[1:]
    s = s.replace(",", "")
    whole, frac = s.split(".", 1)
    cents = int(whole or "0") * 100 + int(frac)
    return -cents if negative else cents


def parse_tags(text: str):
    tags = {tag.strip() for tag in text.split(",") if tag.strip()}
    return sorted(tags)


def read_records(path: Path):
    text = path.read_text(encoding="utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    records = []
    buf = None
    for line in text.split("\n"):
        if buf is None:
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("#"):
                continue
            if stripped == HEADER:
                continue
            buf = line
        else:
            buf += "\n" + line
        if buf.count('"') % 2 == 1:
            continue
        records.append(buf)
        buf = None
    if buf is not None:
        records.append(buf)
    return records


def main():
    merged = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv")):
        for record in read_records(path):
            raw_fields = split_fields(record)
            fields = [clean_field(f) for f in raw_fields]
            while len(fields) < 5:
                fields.append("")
            rid, name, note, amount, tags = fields[:5]
            merged[rid] = {
                "id": rid,
                "name": name,
                "note": note if note else "",
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for rid in sorted(merged):
            fh.write(json.dumps(merged[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
