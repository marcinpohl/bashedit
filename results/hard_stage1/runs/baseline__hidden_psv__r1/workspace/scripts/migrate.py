#!/usr/bin/env python3
"""Parse data/batch_*.psv files into out/records.jsonl."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-)?\$?([0-9][0-9,]*)\.([0-9]{2})$")


def parse_amount(raw):
    match = AMOUNT_RE.match(raw.strip())
    if not match:
        raise ValueError(f"invalid amount: {raw!r}")
    sign, whole, frac = match.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac)
    if sign:
        cents = -cents
    return cents


def parse_record(text, pos):
    """Parse one logical record starting at pos.

    Returns (fields, new_pos), where new_pos is just after the terminating
    newline (or len(text)).
    """
    n = len(text)
    fields = []
    while True:
        # Skip leading whitespace before a field.
        while pos < n and text[pos] != "\n" and text[pos].isspace():
            pos += 1

        if pos < n and text[pos] == '"':
            # Quoted field; may span physical lines.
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
            # Trim whitespace outside the closing quote.
            while pos < n and text[pos] != "\n" and text[pos].isspace():
                pos += 1
            # Consume any unexpected trailing characters up to delimiter.
            while pos < n and text[pos] not in ("|", "\n"):
                pos += 1
        else:
            start = pos
            while pos < n and text[pos] not in ("|", "\n"):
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


def parse_file(path):
    text = path.read_text(encoding="utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n")

    n = len(text)
    pos = 0
    records = []
    while pos < n:
        line_end = text.find("\n", pos)
        if line_end == -1:
            line_end = n
        line = text[pos:line_end]
        stripped = line.strip()
        if stripped == "" or stripped.startswith("#") or stripped.strip() == HEADER:
            pos = line_end + 1 if line_end < n else n
            continue

        fields, pos = parse_record(text, pos)
        fields += [""] * (5 - len(fields))
        rid, name, note, amount_raw, tags_raw = fields[:5]
        tags = sorted({tag.strip() for tag in tags_raw.split(",") if tag.strip()})
        records.append(
            {
                "id": rid,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount_raw),
                "tags": tags,
            }
        )
    return records


def main():
    by_id = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        for record in parse_file(path):
            by_id[record["id"]] = record

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as out:
        for rid in sorted(by_id):
            out.write(json.dumps(by_id[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
