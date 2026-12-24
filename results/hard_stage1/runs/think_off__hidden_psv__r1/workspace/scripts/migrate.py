#!/usr/bin/env python3
"""Migrate data/batch_*.psv files into out/records.jsonl."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"

AMOUNT_RE = re.compile(r"^(-?)(\$?)(\d+(?:,\d+)*)\.(\d{2})$")
HEADER = ["id", "name", "note", "amount", "tags"]


def detect_quote_state(line):
    """Classify a physical line at logical-record level.

    Returns (kind, ends_in_quote) where kind is one of:
    'blank', 'comment', 'other'.
    """
    n = len(line)
    i = 0
    while i < n and line[i] in " \t":
        i += 1
    if i >= n:
        return "blank", False
    if line[i] == "#":
        return "comment", False

    in_quotes = False
    at_field_start = True
    while i < n:
        ch = line[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < n and line[i + 1] == '"':
                    i += 2
                    continue
                in_quotes = False
                i += 1
                continue
            i += 1
            continue
        if ch == "|":
            at_field_start = True
            i += 1
            continue
        if ch == '"' and at_field_start:
            in_quotes = True
            i += 1
            continue
        if ch == " ":
            # Whitespace after a closing quote before a delimiter is padding.
            j = i
            while j < n and line[j] in " \t":
                j += 1
            if j < n and line[j] == "|":
                at_field_start = True
                i = j
                continue
        if ch in " \t":
            i += 1
            continue
        at_field_start = False
        i += 1
    return "other", in_quotes


def split_fields(line):
    """Split a logical record into fields; returns list of values."""
    fields = []
    n = len(line)
    i = 0
    while True:
        while i < n and line[i] in " \t":
            i += 1
        if i < n and line[i] == '"':
            i += 1
            buf = []
            while i < n:
                ch = line[i]
                if ch == '"':
                    if i + 1 < n and line[i + 1] == '"':
                        buf.append('"')
                        i += 2
                        continue
                    i += 1
                    break
                buf.append(ch)
                i += 1
            # Skip padding whitespace up to the next delimiter or end.
            while i < n and line[i] in " \t":
                i += 1
            fields.append("".join(buf))
            if i < n and line[i] == "|":
                i += 1
                continue
            return fields
        end = line.find("|", i)
        if end == -1:
            fields.append(line[i:].strip())
            return fields
        fields.append(line[i:end].strip())
        i = end + 1
        if i == n:
            fields.append("")
            return fields


def read_records(text):
    """Yield logical records as lists of parsed field values."""
    lines = text.split("\n")
    idx = 0
    total = len(lines)
    while idx < total:
        line = lines[idx]
        kind, in_quotes = detect_quote_state(line)
        if not in_quotes and kind in ("blank", "comment"):
            idx += 1
            continue
        idx += 1
        logical = line
        if in_quotes:
            while in_quotes and idx < total:
                logical += "\n" + lines[idx]
                idx += 1
                in_quotes = detect_quote_state(logical)[1]
        yield split_fields(logical)


def parse_amount(raw):
    m = AMOUNT_RE.match(raw.strip())
    if not m:
        raise ValueError(f"invalid amount: {raw!r}")
    neg, _dollar, whole, frac = m.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac)
    return -cents if neg else cents


def parse_tags(raw):
    return sorted({t.strip() for t in raw.split(",") if t.strip()})


def load_records():
    records = {}
    paths = sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name)
    for path in paths:
        text = path.read_text(encoding="utf-8")
        if text.startswith("\ufeff"):
            text = text[1:]
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        for values in read_records(text):
            if values == HEADER:
                continue
            if len(values) != 5:
                raise ValueError(
                    f"{path.name}: expected 5 fields, got {len(values)}: {values!r}"
                )
            rec_id, name, note, amount_raw, tags_raw = values
            records[rec_id] = {
                "id": rec_id,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount_raw),
                "tags": parse_tags(tags_raw),
            }
    return [records[k] for k in sorted(records)]


def main():
    records = load_records()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
