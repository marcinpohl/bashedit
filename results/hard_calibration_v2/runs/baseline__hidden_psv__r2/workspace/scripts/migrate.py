#!/usr/bin/env python3
"""Migrate batch PSV files into a sorted JSONL records file."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"

AMOUNT_RE = re.compile(r"^(-)?\$?([0-9,]+)\.(\d{2})$")


def split_fields(line):
    """Split a PSV line on pipes outside double-quoted values."""
    fields = []
    buf = []
    in_quotes = False
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < n and line[i + 1] == '"':
                    buf.append('""')
                    i += 2
                    continue
                in_quotes = False
                buf.append('"')
            else:
                buf.append(ch)
        else:
            if ch == '"':
                in_quotes = True
                buf.append('"')
            elif ch == "|":
                fields.append("".join(buf))
                buf = []
            else:
                buf.append(ch)
        i += 1
    fields.append("".join(buf))
    return fields


def parse_field(raw):
    """Trim a field and unquote/unescape it if it is double-quoted."""
    s = raw.strip()
    if not s.startswith('"'):
        return s
    out = []
    i = 1
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == '"':
            if i + 1 < n and s[i + 1] == '"':
                out.append('"')
                i += 2
                continue
            break
        out.append(ch)
        i += 1
    return "".join(out)


def parse_amount(text):
    m = AMOUNT_RE.fullmatch(text.strip())
    if not m:
        raise ValueError(f"invalid amount: {text!r}")
    negative = m.group(1) is not None
    whole = int(m.group(2).replace(",", ""))
    cents = whole * 100 + int(m.group(3))
    return -cents if negative else cents


def parse_tags(text):
    if not text.strip():
        return []
    tags = {tag.strip() for tag in text.split(",") if tag.strip()}
    return sorted(tags)


def is_header(fields):
    return len(fields) >= 5 and [
        f.strip().lower() for f in fields[:5]
    ] == ["id", "name", "note", "amount", "tags"]


def process_line(line, records):
    raw = line.strip("\r\n")
    if not raw.strip():
        return
    if raw.lstrip().startswith("#"):
        return
    fields = split_fields(raw)
    if is_header(fields):
        return
    fields = fields + [""] * (5 - len(fields))
    rid = parse_field(fields[0])
    name = parse_field(fields[1])
    note = parse_field(fields[2])
    amount_cents = parse_amount(parse_field(fields[3]))
    tags = parse_tags(parse_field(fields[4]))
    records[rid] = {
        "id": rid,
        "name": name,
        "note": note,
        "amount_cents": amount_cents,
        "tags": tags,
    }


def main():
    records = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv")):
        text = path.read_text(encoding="utf-8")
        if text.startswith("\ufeff"):
            text = text[1:]
        for line in text.splitlines():
            process_line(line, records)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for rid in sorted(records):
            fh.write(json.dumps(records[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
