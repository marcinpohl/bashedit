#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER_FIELDS = ["id", "name", "note", "amount", "tags"]
AMOUNT_RE = re.compile(r"^(-?)(\$?)(\d[\d,]*)\.(\d{2})$")


def read_text(path):
    text = path.read_text(encoding="utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def split_fields(record):
    fields = []
    cur = []
    in_quotes = False
    i = 0
    n = len(record)
    while i < n:
        ch = record[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < n and record[i + 1] == '"':
                    cur.append('""')
                    i += 2
                    continue
                in_quotes = False
                cur.append(ch)
            else:
                cur.append(ch)
        else:
            if ch == '"':
                in_quotes = True
                cur.append(ch)
            elif ch == '|':
                fields.append("".join(cur))
                cur = []
            else:
                cur.append(ch)
        i += 1
    fields.append("".join(cur))
    return fields


def unquote_field(raw):
    s = raw.strip()
    if len(s) >= 2 and s.startswith('"') and s.endswith('"'):
        return s[1:-1].replace('""', '"')
    return s


def parse_amount(raw):
    s = unquote_field(raw).strip()
    m = AMOUNT_RE.match(s)
    if not m:
        raise ValueError(f"invalid amount: {raw!r}")
    sign, _dollar, dollars, cents = m.groups()
    value = int(dollars.replace(",", "")) * 100 + int(cents)
    return -value if sign == "-" else value


def parse_tags(raw):
    s = unquote_field(raw)
    if s == "":
        return []
    tags = {t.strip() for t in s.split(",") if t.strip()}
    return sorted(tags)


def extract_records(text):
    records = []
    i = 0
    n = len(text)
    while i < n:
        newline = text.find("\n", i)
        line_end = n if newline == -1 else newline
        line = text[i:line_end]
        stripped = line.strip()
        if stripped == "" or stripped.startswith("#"):
            i = line_end + 1
            continue
        if '"' not in line and [f.strip() for f in line.split("|")] == HEADER_FIELDS:
            i = line_end + 1
            continue

        # Read one logical record, possibly spanning multiple physical lines.
        buf = []
        in_quotes = False
        j = i
        while j < n:
            ch = text[j]
            if in_quotes:
                if ch == '"':
                    if j + 1 < n and text[j + 1] == '"':
                        buf.append('""')
                        j += 2
                        continue
                    in_quotes = False
                    buf.append(ch)
                else:
                    buf.append(ch)
            else:
                if ch == '"':
                    in_quotes = True
                    buf.append(ch)
                elif ch == "\n":
                    j += 1
                    break
                else:
                    buf.append(ch)
            j += 1
        i = j

        raw_fields = split_fields("".join(buf))
        if len(raw_fields) != 5:
            raise ValueError(f"expected 5 fields, got {len(raw_fields)}: {buf!r}")
        rec_id, name, note, amount, tags = raw_fields
        records.append(
            {
                "id": unquote_field(rec_id),
                "name": unquote_field(name),
                "note": unquote_field(note),
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }
        )
    return records


def main():
    by_id = {}
    for path in sorted((ROOT / "data").glob("batch_*.psv"), key=lambda p: p.name):
        for rec in extract_records(read_text(path)):
            by_id[rec["id"]] = rec

    out_dir = ROOT / "out"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / "records.jsonl"
    with out_path.open("w", encoding="utf-8", newline="\n") as fh:
        for rec_id in sorted(by_id):
            fh.write(json.dumps(by_id[rec_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
