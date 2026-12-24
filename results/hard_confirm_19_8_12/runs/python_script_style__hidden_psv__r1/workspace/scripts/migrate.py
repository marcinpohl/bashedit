#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER_FIELDS = ["id", "name", "note", "amount", "tags"]
AMOUNT_RE = re.compile(r"^(-)?\$?([0-9][0-9,]*)\.([0-9]{2})$")


def strip_bom(text):
    return text[1:] if text.startswith("\ufeff") else text


def normalize_text(text):
    return strip_bom(text).replace("\r\n", "\n")


def update_quote_state(line, in_quote):
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_quote:
            if ch == '"':
                if i + 1 < n and line[i + 1] == '"':
                    i += 2
                    continue
                in_quote = False
        else:
            if ch == '"':
                in_quote = True
        i += 1
    return in_quote


def is_header_line(line):
    parts = [part.strip() for part in line.split("|")]
    return parts == HEADER_FIELDS


def iter_records(path):
    text = normalize_text(path.read_text(encoding="utf-8"))
    lines = text.split("\n")
    current = []
    in_quote = False

    def flush_record():
        nonlocal current
        if current:
            record = "\n".join(current)
            current = []
            return record
        return None

    for line in lines:
        if not in_quote:
            stripped = line.strip()
            if not stripped:
                continue
            if line.lstrip().startswith("#"):
                continue
            if is_header_line(stripped):
                continue
        current.append(line)
        in_quote = update_quote_state(line, in_quote)
        if not in_quote:
            record = flush_record()
            if record is not None:
                yield record

    if current:
        yield "\n".join(current)


def split_fields(record):
    fields = []
    buf = []
    in_quote = False
    i = 0
    n = len(record)
    while i < n:
        ch = record[i]
        if in_quote:
            if ch == '"':
                if i + 1 < n and record[i + 1] == '"':
                    buf.append('""')
                    i += 2
                    continue
                in_quote = False
            buf.append(ch)
            i += 1
        else:
            if ch == '"':
                in_quote = True
                buf.append(ch)
            elif ch == "|":
                fields.append("".join(buf))
                buf = []
            else:
                buf.append(ch)
            i += 1
    fields.append("".join(buf))
    return fields


def parse_field(raw):
    left = raw.lstrip()
    if left.startswith('"'):
        out = []
        i = 1
        n = len(left)
        while i < n:
            ch = left[i]
            if ch == '"':
                if i + 1 < n and left[i + 1] == '"':
                    out.append('"')
                    i += 2
                    continue
                break
            out.append(ch)
            i += 1
        return "".join(out)
    return raw.strip()


def parse_amount_cents(raw):
    value = raw.strip()
    match = AMOUNT_RE.fullmatch(value)
    if not match:
        raise ValueError(f"Invalid amount: {raw!r}")
    sign, whole, frac = match.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac)
    return -cents if sign else cents


def parse_tags(raw):
    tags = {part.strip() for part in raw.split(",") if part.strip()}
    return sorted(tags)


def parse_record(record):
    fields = split_fields(record)
    if len(fields) < 5:
        fields.extend([""] * (5 - len(fields)))
    if len(fields) > 5:
        raise ValueError(f"Too many fields in record: {record!r}")
    values = [parse_field(field) for field in fields]
    record_id, name, note, amount, tags = values
    return {
        "id": record_id,
        "name": name,
        "note": note,
        "amount_cents": parse_amount_cents(amount),
        "tags": parse_tags(tags),
    }


def main():
    records_by_id = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        for logical_record in iter_records(path):
            record = parse_record(logical_record)
            records_by_id[record["id"]] = record

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as handle:
        for record_id in sorted(records_by_id):
            handle.write(json.dumps(records_by_id[record_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
