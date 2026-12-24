#!/usr/bin/env python3
"""Migrate pipe-separated batch files into out/records.jsonl."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^-?\$?(?:\d{1,3}(?:,\d{3})+|\d+)\.\d{2}$")


def normalize_text(raw):
    if raw.startswith("\ufeff"):
        raw = raw[1:]
    return raw.replace("\r\n", "\n").replace("\r", "\n")


def parse_record(text, pos):
    """Parse one logical record starting at pos. Returns (fields, next_pos)."""
    n = len(text)
    fields = []
    while True:
        # Skip leading whitespace before a field (not newlines: newline ends record).
        while pos < n and text[pos] in " \t":
            pos += 1
        if pos < n and text[pos] == '"':
            pos += 1
            buf = []
            while pos < n:
                ch = text[pos]
                if ch == '"':
                    if pos + 1 < n and text[pos + 1] == '"':
                        buf.append('"')
                        pos += 2
                        continue
                    pos += 1
                    break
                buf.append(ch)
                pos += 1
            value = "".join(buf)
            # Skip whitespace after closing quote up to delimiter/newline.
            while pos < n and text[pos] in " \t":
                pos += 1
        else:
            start = pos
            while pos < n and text[pos] not in "|\n":
                pos += 1
            value = text[start:pos].strip()
        fields.append(value)
        if pos < n and text[pos] == "|":
            pos += 1
            continue
        if pos < n and text[pos] == "\n":
            pos += 1
        break
    return fields, pos


def parse_amount(value):
    value = value.strip()
    if not AMOUNT_RE.match(value):
        raise ValueError(f"invalid amount: {value!r}")
    sign = -1 if value.startswith("-") else 1
    digits = value.lstrip("-").lstrip("$").replace(",", "")
    whole, frac = digits.split(".")
    return sign * (int(whole) * 100 + int(frac))


def parse_tags(value):
    tags = {part.strip() for part in value.split(",") if part.strip()}
    return sorted(tags)


def migrate():
    records = {}
    for path in sorted((ROOT / "data").glob("batch_*.psv"), key=lambda p: p.name):
        text = normalize_text(path.read_text(encoding="utf-8"))
        pos = 0
        n = len(text)
        while pos < n:
            line_end = text.find("\n", pos)
            if line_end == -1:
                line_end = n
            line = text[pos:line_end]
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or stripped == HEADER:
                pos = line_end + 1 if line_end < n else n
                continue
            fields, pos = parse_record(text, pos)
            fields += [""] * (5 - len(fields))
            rid, name, note, amount, tags = fields[:5]
            records[rid] = {
                "id": rid,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }
    out_dir = ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "records.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for rid in sorted(records):
            fh.write(json.dumps(records[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    migrate()
