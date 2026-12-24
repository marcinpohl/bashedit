#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"

HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?(\d[\d,]*)\.(\d{2})$")


def parse_record(text):
    """Parse one logical record into fields.

    Returns (fields, complete). complete is False if the text ends inside an
    unterminated quoted field (meaning more physical lines are needed).
    """
    fields = []
    i = 0
    n = len(text)
    while True:
        # Skip leading whitespace before a field.
        while i < n and text[i] in " \t":
            i += 1
        if i < n and text[i] == '"':
            i += 1
            buf = []
            complete = False
            while i < n:
                ch = text[i]
                if ch == '"':
                    if i + 1 < n and text[i + 1] == '"':
                        buf.append('"')
                        i += 2
                        continue
                    i += 1
                    complete = True
                    break
                buf.append(ch)
                i += 1
            fields.append("".join(buf))
            if not complete:
                return fields, False
            # Consume whitespace after the closing quote until separator.
            while i < n and text[i] in " \t":
                i += 1
        else:
            start = i
            while i < n and text[i] != "|":
                i += 1
            fields.append(text[start:i].strip())
        if i >= n:
            return fields, True
        if text[i] == "|":
            i += 1
            if i == n:
                # Trailing empty field.
                fields.append("")
                return fields, True
        else:
            # Unexpected character after closing quote: treat as separator text.
            i += 1


def parse_amount(raw):
    s = raw.strip()
    m = AMOUNT_RE.match(s)
    if not m:
        raise ValueError(f"invalid amount: {raw!r}")
    sign = -1 if m.group(1) == "-" else 1
    dollars = int(m.group(2).replace(",", ""))
    cents = int(m.group(3))
    return sign * (dollars * 100 + cents)


def parse_tags(raw):
    tags = {tag.strip() for tag in raw.split(",") if tag.strip()}
    return sorted(tags)


def parse_file(path, records):
    text = path.read_bytes().decode("utf-8-sig")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped == "" or line.lstrip().startswith("#") or stripped == HEADER:
            i += 1
            continue

        buf = line
        while True:
            fields, complete = parse_record(buf)
            if complete:
                break
            i += 1
            if i >= len(lines):
                break
            buf += "\n" + lines[i]

        if len(fields) < 5:
            fields += [""] * (5 - len(fields))
        elif len(fields) > 5:
            # Rejoin extras into the last field defensively.
            fields = fields[:4] + ["|".join(fields[4:])]

        rec_id, name, note, amount, tags = fields[:5]
        rec_id = rec_id.strip()
        if rec_id == "":
            i += 1
            continue
        record = {
            "id": rec_id,
            "name": name,
            "note": note,
            "amount_cents": parse_amount(amount),
            "tags": parse_tags(tags),
        }
        records[rec_id] = record
        i += 1


def main():
    records = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        parse_file(path, records)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for rec_id in sorted(records):
            fh.write(json.dumps(records[rec_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
