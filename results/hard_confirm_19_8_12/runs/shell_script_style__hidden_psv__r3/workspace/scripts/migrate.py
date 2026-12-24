#!/usr/bin/env python3
"""Migrate pipe-separated batch files into out/records.jsonl."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER_FIELDS = ["id", "name", "note", "amount", "tags"]
AMOUNT_RE = re.compile(r"^(-?)\$?(\d{1,3}(?:,\d{3})*|\d+)\.(\d{2})$")


def is_skippable_line(text):
    stripped = text.strip()
    if not stripped or stripped.startswith("#"):
        return True
    if stripped == "id | name | note | amount | tags":
        return True
    parts = [p.strip() for p in text.split("|")]
    return parts == HEADER_FIELDS


def parse_field(text, pos):
    """Parse one field starting at pos; return (value, new_pos)."""
    n = len(text)
    while pos < n and text[pos] in " \t":
        pos += 1
    if pos < n and text[pos] == '"':
        pos += 1
        chars = []
        while pos < n:
            ch = text[pos]
            if ch == '"':
                if pos + 1 < n and text[pos + 1] == '"':
                    chars.append('"')
                    pos += 2
                else:
                    pos += 1
                    break
            else:
                chars.append(ch)
                pos += 1
        value = "".join(chars)
        while pos < n and text[pos] in " \t":
            pos += 1
        return value, pos
    start = pos
    while pos < n and text[pos] not in "|\n":
        pos += 1
    return text[start:pos].strip(" \t"), pos


def parse_records(text):
    records = []
    pos = 0
    n = len(text)
    while pos < n:
        # At the start of a physical line, outside any quoted field.
        end = text.find("\n", pos)
        line_end = n if end == -1 else end
        line = text[pos:line_end]
        if is_skippable_line(line):
            pos = line_end + 1 if end != -1 else n
            continue

        fields = []
        while len(fields) < 5:
            value, pos = parse_field(text, pos)
            fields.append(value)
            if len(fields) < 5:
                if pos < n and text[pos] == "|":
                    pos += 1
                else:
                    # Missing trailing fields.
                    while len(fields) < 5:
                        fields.append("")
                    break
        # Consume the remainder of the logical record line.
        while pos < n and text[pos] != "\n":
            if text[pos] == "|":
                pos += 1
            else:
                break
        if pos < n and text[pos] == "\n":
            pos += 1
        records.append(fields)
    return records


def parse_amount(raw):
    value = raw.strip()
    m = AMOUNT_RE.match(value)
    if not m:
        raise ValueError(f"Invalid amount: {raw!r}")
    sign, whole, frac = m.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac)
    return -cents if sign == "-" else cents


def main():
    merged = {}
    for path in sorted(Path("data").glob("batch_*.psv")):
        text = path.read_bytes().decode("utf-8")
        if text.startswith("\ufeff"):
            text = text[1:]
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        for fields in parse_records(text):
            rid, name, note, amount, tags = fields
            tag_list = sorted({t.strip() for t in tags.split(",") if t.strip()})
            merged[rid] = {
                "id": rid,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": tag_list,
            }

    out_dir = Path("out")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "records.jsonl"
    with out_path.open("w", encoding="utf-8", newline="\n") as fh:
        for rid in sorted(merged):
            fh.write(json.dumps(merged[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
