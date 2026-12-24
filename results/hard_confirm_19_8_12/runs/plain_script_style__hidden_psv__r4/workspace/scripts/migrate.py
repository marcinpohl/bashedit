#!/usr/bin/env python3
"""Migrate pipe-separated batch files into sorted JSONL records."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-)?\$?(\d{1,3}(?:,\d{3})*|\d+)\.(\d{2})$")


def read_records(path: Path):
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
        if not stripped or stripped.startswith("#") or stripped == HEADER:
            i += 1
            continue

        parts = [line]
        in_quotes = False
        k = 0
        while k < len(line):
            ch = line[k]
            if in_quotes:
                if ch == '"':
                    if k + 1 < len(line) and line[k + 1] == '"':
                        k += 1
                    else:
                        in_quotes = False
            elif ch == '"':
                in_quotes = True
            k += 1

        i += 1
        while in_quotes and i < len(lines):
            next_line = lines[i]
            parts.append(next_line)
            k = 0
            while k < len(next_line):
                ch = next_line[k]
                if in_quotes:
                    if ch == '"':
                        if k + 1 < len(next_line) and next_line[k + 1] == '"':
                            k += 1
                        else:
                            in_quotes = False
                elif ch == '"':
                    in_quotes = True
                k += 1
            i += 1

        records.append("\n".join(parts))
    return records


def split_fields(record: str):
    fields = []
    current = []
    in_quotes = False
    k = 0
    while k < len(record):
        ch = record[k]
        if in_quotes:
            if ch == '"':
                if k + 1 < len(record) and record[k + 1] == '"':
                    current.append('""')
                    k += 2
                    continue
                in_quotes = False
                current.append(ch)
            else:
                current.append(ch)
        elif ch == '"':
            in_quotes = True
            current.append(ch)
        elif ch == "|":
            fields.append("".join(current))
            current = []
        else:
            current.append(ch)
        k += 1
    fields.append("".join(current))
    return fields


def parse_field(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value.startswith('"') and value.endswith('"'):
        return value[1:-1].replace('""', '"')
    return value


def parse_amount(raw: str) -> int:
    value = raw.strip()
    match = AMOUNT_RE.match(value)
    if not match:
        raise ValueError(f"Invalid amount: {raw!r}")
    sign, digits, cents = match.groups()
    whole = int(digits.replace(",", ""))
    result = whole * 100 + int(cents)
    return -result if sign else result


def parse_tags(raw: str):
    value = raw.strip()
    if not value:
        return []
    tags = {tag.strip() for tag in value.split(",") if tag.strip()}
    return sorted(tags)


def main():
    by_id = {}
    for path in sorted((ROOT / "data").glob("batch_*.psv"), key=lambda p: p.name):
        for logical in read_records(path):
            fields = split_fields(logical)
            if len(fields) != 5:
                raise ValueError(f"Expected 5 fields in {path}: {logical!r}")
            id_, name, note, amount, tags = (parse_field(f) for f in fields)
            by_id[id_] = {
                "id": id_,
                "name": name,
                "note": note or "",
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }

    out_dir = ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "records.jsonl"
    with out_path.open("w", encoding="utf-8", newline="\n") as fh:
        for id_ in sorted(by_id):
            fh.write(json.dumps(by_id[id_], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
