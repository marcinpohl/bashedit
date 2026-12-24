#!/usr/bin/env python3
"""Migrate PSV batch files into sorted JSONL records."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?([0-9][0-9,]*)\.([0-9]{2})$")


def is_header(line: str) -> bool:
    stripped = line.strip()
    if stripped == HEADER:
        return True
    parts = [part.strip() for part in stripped.split("|")]
    return parts == ["id", "name", "note", "amount", "tags"]


def logical_records(text: str):
    """Yield record strings, respecting quoted multi-line fields."""
    current = []
    in_quotes = False
    for line in text.split("\n"):
        if not in_quotes:
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or is_header(line):
                continue
            current = [line]
        else:
            current.append(line)

        i = 0
        while i < len(line):
            ch = line[i]
            if ch == '"':
                if in_quotes and i + 1 < len(line) and line[i + 1] == '"':
                    i += 2
                    continue
                in_quotes = not in_quotes
            i += 1

        if not in_quotes:
            yield "\n".join(current)


def split_fields(record: str):
    fields = []
    buf = []
    in_quotes = False
    i = 0
    while i < len(record):
        ch = record[i]
        if ch == '"':
            if in_quotes and i + 1 < len(record) and record[i + 1] == '"':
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


def parse_field(raw: str) -> str:
    s = raw.lstrip()
    if s.startswith('"'):
        out = []
        i = 1
        while i < len(s):
            ch = s[i]
            if ch == '"':
                if i + 1 < len(s) and s[i + 1] == '"':
                    out.append('"')
                    i += 2
                    continue
                break
            out.append(ch)
            i += 1
        return "".join(out)
    return raw.strip()


def parse_amount(raw: str) -> int:
    value = parse_field(raw).strip()
    match = AMOUNT_RE.match(value)
    if not match:
        raise ValueError(f"Invalid amount: {raw!r}")
    sign, digits, cents = match.groups()
    total = int(digits.replace(",", "")) * 100 + int(cents)
    return -total if sign else total


def parse_tags(raw: str):
    value = parse_field(raw)
    if not value.strip():
        return []
    tags = {tag.strip() for tag in value.split(",")}
    tags.discard("")
    return sorted(tags)


def parse_file(path: Path):
    text = path.read_text(encoding="utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    records = []
    for record in logical_records(text):
        fields = split_fields(record)
        if len(fields) != 5:
            raise ValueError(f"{path}: expected 5 fields, got {len(fields)}: {record!r}")
        rid = parse_field(fields[0])
        name = parse_field(fields[1])
        note = parse_field(fields[2])
        amount = parse_amount(fields[3])
        tags = parse_tags(fields[4])
        records.append(
            {
                "id": rid,
                "name": name,
                "note": note,
                "amount_cents": amount,
                "tags": tags,
            }
        )
    return records


def main():
    by_id = {}
    for path in sorted((ROOT / "data").glob("batch_*.psv"), key=lambda p: p.name):
        for record in parse_file(path):
            by_id[record["id"]] = record

    out_dir = ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "records.jsonl"
    with out_path.open("w", encoding="utf-8", newline="\n") as handle:
        for rid in sorted(by_id):
            handle.write(json.dumps(by_id[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
