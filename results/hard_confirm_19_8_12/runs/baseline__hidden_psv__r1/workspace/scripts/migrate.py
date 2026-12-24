#!/usr/bin/env python3
"""Migrate pipe-separated batch files into out/records.jsonl."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER = ["id", "name", "note", "amount", "tags"]

AMOUNT_RE = re.compile(r"^(-?)\$?([0-9]{1,3}(?:,[0-9]{3})*|[0-9]+)\.([0-9]{2})$")


def scan_quotes(line, in_quote):
    """Return quote state after scanning a physical line."""
    for ch in line:
        if ch == '"':
            in_quote = not in_quote
    return in_quote


def split_fields(record):
    """Split a logical record on unquoted pipes, then decode fields."""
    raw_fields = []
    buf = []
    in_quote = False
    for ch in record:
        if ch == '"':
            in_quote = not in_quote
            buf.append(ch)
        elif ch == "|" and not in_quote:
            raw_fields.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    raw_fields.append("".join(buf))

    fields = []
    for raw in raw_fields:
        trimmed = raw.strip()
        if len(trimmed) >= 2 and trimmed[0] == '"' and trimmed[-1] == '"':
            fields.append(trimmed[1:-1].replace('""', '"'))
        else:
            fields.append(trimmed)
    return fields


def parse_amount(text):
    text = text.strip()
    match = AMOUNT_RE.match(text)
    if not match:
        raise ValueError(f"invalid amount: {text!r}")
    sign, whole, cents = match.groups()
    total = int(whole.replace(",", "")) * 100 + int(cents)
    return -total if sign == "-" else total


def is_header(line):
    stripped = line.strip()
    if not stripped:
        return False
    parts = [part.strip() for part in stripped.split("|")]
    return parts == HEADER


def parse_file(path):
    text = path.read_text(encoding="utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    records = []
    buffer = None
    in_quote = False

    for line in text.split("\n"):
        if not in_quote:
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or is_header(line):
                continue
            buffer = line
        else:
            buffer += "\n" + line

        in_quote = scan_quotes(line, in_quote)
        if not in_quote:
            records.append(buffer)
            buffer = None

    if in_quote and buffer is not None:
        # Unterminated quote: treat remaining text as a final record.
        records.append(buffer)

    parsed = []
    for record in records:
        fields = split_fields(record)
        while len(fields) < 5:
            fields.append("")
        rec_id, name, note, amount_text, tags_text = fields[:5]
        tags = sorted({tag.strip() for tag in tags_text.split(",") if tag.strip()})
        parsed.append(
            {
                "id": rec_id,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount_text),
                "tags": tags,
            }
        )
    return parsed


def main():
    by_id = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        for record in parse_file(path):
            by_id[record["id"]] = record

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        json.dumps(by_id[key], ensure_ascii=False)
        for key in sorted(by_id)
    ]
    OUT_PATH.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


if __name__ == "__main__":
    main()
