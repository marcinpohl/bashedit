#!/usr/bin/env python3
"""Migrate data/batch_*.psv files into out/records.jsonl."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-)?\$?([0-9][0-9,]*)\.(\d{2})$")


def normalize(text: str) -> str:
    if text.startswith("\ufeff"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def parse_record(text: str, start: int):
    """Parse one logical record starting at index start.

    Returns (fields, next_index).
    """
    fields = []
    current = []
    in_quote = False
    after_quote = False
    field_quoted = False
    i = start
    n = len(text)

    def finish_field():
        nonlocal current, field_quoted, after_quote, in_quote
        value = "".join(current)
        if not field_quoted:
            value = value.strip()
        fields.append(value)
        current = []
        field_quoted = False
        after_quote = False
        in_quote = False

    while i < n:
        c = text[i]
        if in_quote:
            if c == '"':
                if i + 1 < n and text[i + 1] == '"':
                    current.append('"')
                    i += 2
                    continue
                in_quote = False
                after_quote = True
                i += 1
                continue
            current.append(c)
            i += 1
            continue

        if c == "\n":
            finish_field()
            return fields, i + 1

        if after_quote:
            if c == "|":
                finish_field()
                i += 1
                continue
            if c == '"':
                # Stray quote after closing quote; treat literally.
                current.append(c)
            elif not c.isspace():
                current.append(c)
            i += 1
            continue

        if c == "|":
            finish_field()
            i += 1
            continue

        if c == '"':
            if not "".join(current).strip():
                current = []
                field_quoted = True
                in_quote = True
                i += 1
                continue
            current.append(c)
            i += 1
            continue

        current.append(c)
        i += 1

    finish_field()
    return fields, n


def parse_amount(raw: str) -> int:
    value = raw.strip()
    match = AMOUNT_RE.match(value)
    if not match:
        raise ValueError(f"invalid amount: {raw!r}")
    negative, dollars, cents = match.groups()
    total = int(dollars.replace(",", "")) * 100 + int(cents)
    return -total if negative else total


def parse_tags(raw: str):
    tags = {tag.strip() for tag in raw.split(",") if tag.strip()}
    return sorted(tags)


def parse_file(path: Path):
    text = normalize(path.read_text(encoding="utf-8"))
    records = []
    i = 0
    n = len(text)
    while i < n:
        line_end = text.find("\n", i)
        if line_end == -1:
            line_end = n
        line = text[i:line_end]
        stripped = line.strip()
        if not stripped or line.lstrip().startswith("#") or stripped == HEADER:
            i = line_end + 1
            continue
        fields, next_i = parse_record(text, i)
        while len(fields) < 5:
            fields.append("")
        record_id, name, note, amount, tags = fields[:5]
        records.append(
            {
                "id": record_id,
                "name": name,
                "note": note if note else "",
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }
        )
        i = next_i
    return records


def main():
    by_id = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        for record in parse_file(path):
            by_id[record["id"]] = record

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as handle:
        for record_id in sorted(by_id):
            handle.write(json.dumps(by_id[record_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
