#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-)?\$?(\d[\d,]*)(?:\.(\d{2}))$")


def split_fields(line):
    fields = []
    buf = []
    i = 0
    n = len(line)
    in_quotes = False
    while i < n:
        ch = line[i]
        if ch == '"':
            if in_quotes and i + 1 < n and line[i + 1] == '"':
                buf.append('""')
                i += 2
                continue
            in_quotes = not in_quotes
            buf.append(ch)
        elif ch == "|" and not in_quotes:
            fields.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    fields.append("".join(buf))
    return fields


def unquote_field(raw):
    value = raw.strip()
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        value = value[1:-1].replace('""', '"')
    return value


def parse_amount(text):
    text = text.strip()
    match = AMOUNT_RE.match(text)
    if not match:
        raise ValueError(f"invalid amount: {text!r}")
    sign, digits, cents = match.groups()
    value = int(digits.replace(",", "")) * 100 + int(cents)
    if sign:
        value = -value
    return value


def parse_tags(text):
    tags = [t.strip() for t in text.split(",")]
    return sorted({t for t in tags if t})


def parse_file(path):
    records = []
    with path.open(encoding="utf-8") as fh:
        for line_no, raw_line in enumerate(fh, 1):
            line = raw_line.rstrip("\r\n")
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or stripped == HEADER:
                continue
            parts = split_fields(line)
            if len(parts) != 5:
                raise ValueError(f"{path}:{line_no}: expected 5 fields, got {len(parts)}")
            rid, name, note, amount, tags = (unquote_field(p) for p in parts)
            records.append(
                {
                    "id": rid,
                    "name": name,
                    "note": note,
                    "amount_cents": parse_amount(amount),
                    "tags": parse_tags(tags),
                }
            )
    return records


def main():
    by_id = {}
    for path in sorted(ROOT.glob("data/batch_*.psv"), key=lambda p: p.name):
        for record in parse_file(path):
            by_id[record["id"]] = record
    out_dir = ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "records.jsonl").open("w", encoding="utf-8") as fh:
        for rid in sorted(by_id):
            fh.write(json.dumps(by_id[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
