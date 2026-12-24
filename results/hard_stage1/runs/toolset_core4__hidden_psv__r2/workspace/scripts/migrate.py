#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?([0-9]+(?:,[0-9]+)*)\.([0-9]{2})$")


def split_logical_records(text: str):
    """Split text into logical records, respecting quoted fields across newlines."""
    records = []
    buf = []
    in_quotes = False
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            if in_quotes and i + 1 < n and text[i + 1] == '"':
                buf.append('""')
                i += 2
                continue
            in_quotes = not in_quotes
            buf.append(ch)
        elif ch == '\n' and not in_quotes:
            records.append(''.join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    if buf:
        records.append(''.join(buf))
    return records


def split_fields(record: str):
    fields = []
    buf = []
    in_quotes = False
    i = 0
    n = len(record)
    while i < n:
        ch = record[i]
        if ch == '"':
            if in_quotes and i + 1 < n and record[i + 1] == '"':
                buf.append('""')
                i += 2
                continue
            in_quotes = not in_quotes
            buf.append(ch)
        elif ch == '|' and not in_quotes:
            fields.append(''.join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    fields.append(''.join(buf))
    return fields


def parse_field(raw: str) -> str:
    s = raw.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1].replace('""', '"')
    return s


def parse_amount(raw: str) -> int:
    m = AMOUNT_RE.match(raw.strip())
    if not m:
        raise ValueError(f"invalid amount: {raw!r}")
    sign, dollars, cents = m.groups()
    value = int(dollars.replace(',', '')) * 100 + int(cents)
    return -value if sign == '-' else value


def parse_tags(raw: str):
    if not raw.strip():
        return []
    return sorted({tag.strip() for tag in raw.split(',') if tag.strip()})


def parse_file(path: Path, records: dict):
    text = path.read_text(encoding='utf-8')
    if text.startswith('\ufeff'):
        text = text[1:]
    text = text.replace('\r\n', '\n').replace('\r', '\n')

    for record in split_logical_records(text):
        stripped = record.strip()
        if not stripped:
            continue
        if stripped.startswith('#'):
            continue
        if stripped == HEADER:
            continue

        fields = split_fields(record)
        if len(fields) != 5:
            raise ValueError(f"{path}: expected 5 fields, got {len(fields)}: {record!r}")
        id_, name, note, amount, tags = (parse_field(f) for f in fields)
        records[id_] = {
            "id": id_,
            "name": name,
            "note": note,
            "amount_cents": parse_amount(amount),
            "tags": parse_tags(tags),
        }


def main():
    records = {}
    for path in sorted((ROOT / "data").glob("batch_*.psv"), key=lambda p: p.name):
        parse_file(path, records)

    out_dir = ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "records.jsonl"
    with out_path.open('w', encoding='utf-8', newline='\n') as fh:
        for id_ in sorted(records):
            fh.write(json.dumps(records[id_], ensure_ascii=False, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    main()
