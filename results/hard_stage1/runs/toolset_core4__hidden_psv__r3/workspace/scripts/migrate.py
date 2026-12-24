#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"

HEADER = ["id", "name", "note", "amount", "tags"]


def read_logical_records(text):
    """Yield logical record strings from normalized text."""
    lines = text.split("\n")
    buf = None
    in_quote = False
    for line in lines:
        if not in_quote:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if buf is None:
                buf = []
        buf.append(line)
        # Update quote state across this physical line.
        i = 0
        n = len(line)
        while i < n:
            c = line[i]
            if c == '"':
                if in_quote and i + 1 < n and line[i + 1] == '"':
                    i += 2
                    continue
                in_quote = not in_quote
            i += 1
        if not in_quote:
            yield "\n".join(buf)
            buf = None
    if buf is not None:
        yield "\n".join(buf)


def split_fields(record):
    fields = []
    cur = []
    in_quote = False
    i = 0
    n = len(record)
    while i < n:
        c = record[i]
        if c == '"':
            if in_quote and i + 1 < n and record[i + 1] == '"':
                cur.append('""')
                i += 2
                continue
            in_quote = not in_quote
            cur.append(c)
        elif c == "|" and not in_quote:
            fields.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    fields.append("".join(cur))
    return fields


def parse_field(raw):
    s = raw.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1].replace('""', '"')
    return s


def parse_amount(value):
    s = value.strip()
    neg = s.startswith("-")
    if neg:
        s = s[1:]
    if s.startswith("$"):
        s = s[1:]
    s = s.replace(",", "")
    dollars, cents = s.split(".")
    amount = int(dollars) * 100 + int(cents)
    return -amount if neg else amount


def parse_tags(value):
    if not value.strip():
        return []
    return sorted({t.strip() for t in value.split(",") if t.strip()})


def main():
    records = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv")):
        text = path.read_text(encoding="utf-8")
        if text.startswith("\ufeff"):
            text = text[1:]
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        for record in read_logical_records(text):
            raw_fields = split_fields(record)
            fields = [parse_field(f) for f in raw_fields]
            if fields == HEADER:
                continue
            if len(fields) != 5:
                continue
            rid, name, note, amount, tags = fields
            records[rid] = {
                "id": rid,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for rid in sorted(records):
            f.write(json.dumps(records[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
