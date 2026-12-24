#!/usr/bin/env python3
"""Migrate pipe-separated batch files into out/records.jsonl."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER = "id | name | note | amount | tags"
FIELD_COUNT = 5

AMOUNT_RE = re.compile(r"^(-?)\$?([0-9][0-9,]*)\.([0-9]{2})$")


def normalize_text(raw: str) -> str:
    if raw.startswith("\ufeff"):
        raw = raw[1:]
    return raw.replace("\r\n", "\n").replace("\r", "\n")


def quotes_balanced(text: str) -> bool:
    in_quotes = False
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if in_quotes:
            if c == '"':
                if i + 1 < n and text[i + 1] == '"':
                    i += 2
                    continue
                in_quotes = False
        else:
            if c == '"':
                in_quotes = True
        i += 1
    return not in_quotes


def iter_logical_records(text: str):
    lines = text.split("\n")
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()
        if stripped == "" or stripped.startswith("#") or stripped == HEADER:
            i += 1
            continue
        parts = [line]
        i += 1
        while not quotes_balanced("\n".join(parts)):
            if i >= n:
                break
            parts.append(lines[i])
            i += 1
        yield "\n".join(parts)


def split_fields(record: str):
    fields = []
    cur = []
    in_quotes = False
    field_quoted = False
    closed = False
    i = 0
    n = len(record)

    def finish_field():
        nonlocal cur, in_quotes, field_quoted, closed
        value = "".join(cur)
        if not field_quoted:
            value = value.strip()
        fields.append(value)
        cur = []
        in_quotes = False
        field_quoted = False
        closed = False

    while i < n:
        c = record[i]
        if in_quotes:
            if c == '"':
                if i + 1 < n and record[i + 1] == '"':
                    cur.append('"')
                    i += 2
                    continue
                in_quotes = False
                closed = True
                i += 1
                continue
            cur.append(c)
            i += 1
            continue

        if c == "|":
            finish_field()
            i += 1
            continue

        if c == '"' and not field_quoted and not closed and "".join(cur).strip() == "":
            cur = []
            in_quotes = True
            field_quoted = True
            i += 1
            continue

        if closed and c.isspace():
            i += 1
            continue

        cur.append(c)
        i += 1

    finish_field()
    return fields


def parse_amount(value: str) -> int:
    value = value.strip()
    match = AMOUNT_RE.match(value)
    if not match:
        raise ValueError(f"invalid amount: {value!r}")
    sign, whole, frac = match.groups()
    dollars = int(whole.replace(",", ""))
    cents = dollars * 100 + int(frac)
    if sign == "-":
        cents = -cents
    return cents


def parse_tags(value: str):
    if value.strip() == "":
        return []
    tags = {part.strip() for part in value.split(",")}
    tags.discard("")
    return sorted(tags)


def parse_record(record: str):
    fields = split_fields(record)
    while len(fields) < FIELD_COUNT:
        fields.append("")
    id_, name, note, amount, tags = fields[:FIELD_COUNT]
    return {
        "id": id_,
        "name": name,
        "note": note,
        "amount_cents": parse_amount(amount),
        "tags": parse_tags(tags),
    }


def main():
    records = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        text = normalize_text(path.read_text(encoding="utf-8"))
        for record in iter_logical_records(text):
            parsed = parse_record(record)
            records[parsed["id"]] = parsed

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as out:
        for record_id in sorted(records):
            out.write(json.dumps(records[record_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
