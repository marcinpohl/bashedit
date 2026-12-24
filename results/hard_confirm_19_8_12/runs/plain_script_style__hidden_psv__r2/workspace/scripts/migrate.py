#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "out" / "records.jsonl"

AMOUNT_RE = re.compile(r"^(-)?\$?(\d[\d,]*)(\.\d{2})$")
HEADER_FIELDS = ["id", "name", "note", "amount", "tags"]


def normalize_text(text):
    if text.startswith("\ufeff"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def split_records(text):
    """Split normalized text into logical records, respecting quoted fields."""
    records = []
    buf = []
    in_quotes = False
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if in_quotes:
            buf.append(ch)
            if ch == '"':
                if i + 1 < n and text[i + 1] == '"':
                    buf.append('"')
                    i += 1
                else:
                    in_quotes = False
            i += 1
            continue

        if ch == '"':
            # Quote starts a quoted field only when the current field so far
            # contains only whitespace.
            field = "".join(buf)
            last_pipe = field.rfind("|")
            prefix = field[last_pipe + 1 :] if last_pipe != -1 else field
            if prefix.strip() == "":
                in_quotes = True
            buf.append(ch)
        elif ch == "\n":
            records.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    if buf:
        records.append("".join(buf))
    return records


def parse_fields(record):
    fields = []
    buf = []
    in_quotes = False
    i = 0
    n = len(record)
    while i < n:
        ch = record[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < n and record[i + 1] == '"':
                    buf.append('"')
                    i += 2
                    continue
                in_quotes = False
                buf.append(ch)
            else:
                buf.append(ch)
            i += 1
            continue

        if ch == '"':
            current = "".join(buf)
            if current.strip() == "":
                in_quotes = True
            buf.append(ch)
        elif ch == "|":
            fields.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    fields.append("".join(buf))

    result = []
    for field in fields:
        stripped = field.strip()
        if len(stripped) >= 2 and stripped.startswith('"') and stripped.endswith('"'):
            inner = stripped[1:-1]
            result.append(inner.replace('""', '"'))
        else:
            result.append(stripped)
    return result


def parse_amount(raw):
    value = raw.strip()
    m = AMOUNT_RE.match(value)
    if not m:
        raise ValueError(f"invalid amount: {raw!r}")
    neg = m.group(1) is not None
    digits = m.group(2).replace(",", "")
    cents_text = m.group(3)[1:]
    cents = int(digits) * 100 + int(cents_text)
    return -cents if neg else cents


def parse_tags(raw):
    tags = []
    for part in raw.split(","):
        tag = part.strip()
        if tag:
            tags.append(tag)
    return sorted(set(tags))


def parse_file(path):
    text = normalize_text(path.read_text(encoding="utf-8"))
    rows = []
    for record in split_records(text):
        stripped = record.strip()
        if not stripped:
            continue
        if record.lstrip().startswith("#"):
            continue
        fields = parse_fields(record)
        if fields == HEADER_FIELDS:
            continue
        if len(fields) != 5:
            raise ValueError(f"{path}: expected 5 fields, got {len(fields)}: {record!r}")
        rid = fields[0].strip()
        name = fields[1]
        note = fields[2]
        amount_cents = parse_amount(fields[3])
        tags = parse_tags(fields[4])
        rows.append(
            {
                "id": rid,
                "name": name,
                "note": note,
                "amount_cents": amount_cents,
                "tags": tags,
            }
        )
    return rows


def main():
    records = {}
    for path in sorted(DATA.glob("batch_*.psv"), key=lambda p: p.name):
        for row in parse_file(path):
            records[row["id"]] = row

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        for rid in sorted(records):
            f.write(json.dumps(records[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
