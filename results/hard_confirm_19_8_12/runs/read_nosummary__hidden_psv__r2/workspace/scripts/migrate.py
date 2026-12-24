#!/usr/bin/env python3
"""Parse data/batch_*.psv files into out/records.jsonl."""

import json
import re
from pathlib import Path

HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?([0-9][0-9,]*)(\.\d{2})$")


def parse_amount(value):
    text = value.strip()
    match = AMOUNT_RE.match(text)
    if not match:
        raise ValueError(f"invalid amount: {value!r}")
    sign, whole, frac = match.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac[1:])
    return -cents if sign else cents


def parse_tags(value):
    tags = []
    seen = set()
    for tag in value.split(","):
        tag = tag.strip()
        if tag and tag not in seen:
            seen.add(tag)
            tags.append(tag)
    tags.sort()
    return tags


def consume_field(text, pos):
    """Consume one pipe-delimited field starting at pos.

    Returns (value, pos_after_delimiter_or_newline, terminated_by_newline).
    """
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
    else:
        start = pos
        while pos < n and text[pos] not in "|\n":
            pos += 1
        value = text[start:pos].strip()

    if pos < n and text[pos] == "|":
        return value, pos + 1, False
    if pos < n and text[pos] == "\n":
        return value, pos + 1, True
    return value, pos, True


def parse_record(text, pos):
    fields = []
    while True:
        value, pos, ended = consume_field(text, pos)
        fields.append(value)
        if ended:
            break
    while len(fields) < 5:
        fields.append("")
    return fields[:5], pos


def parse_file(path):
    text = path.read_text(encoding="utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    records = []
    pos = 0
    n = len(text)
    while pos < n:
        line_end = text.find("\n", pos)
        if line_end == -1:
            line_end = n
        line = text[pos:line_end]
        stripped = line.strip()
        if not stripped or line.lstrip().startswith("#") or stripped == HEADER:
            pos = line_end + 1 if line_end < n else n
            continue
        fields, pos = parse_record(text, pos)
        records.append(fields)
    return records


def main():
    root = Path(__file__).resolve().parent.parent
    output = {}
    for path in sorted((root / "data").glob("batch_*.psv")):
        for rid, name, note, amount, tags in parse_file(path):
            record = {
                "id": rid,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }
            output[rid] = record

    out_dir = root / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "records.jsonl"
    with out_path.open("w", encoding="utf-8", newline="\n") as fh:
        for rid in sorted(output):
            fh.write(json.dumps(output[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
