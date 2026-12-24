#!/usr/bin/env python3
"""Migrate pipe-separated batch files into out/records.jsonl."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER = ["id", "name", "note", "amount", "tags"]
AMOUNT_RE = re.compile(r"^(-?)\$?(\d[\d,]*)\.(\d{2})$")


def normalize_text(raw: str) -> str:
    if raw.startswith("\ufeff"):
        raw = raw[1:]
    raw = raw.replace("\r\n", "\n").replace("\r", "\n")
    return raw


def split_fields(text: str):
    """Split logical record into fields; return (fields, quotes_closed)."""
    fields = []
    i = 0
    n = len(text)
    closed = True
    while True:
        # skip leading whitespace before field
        while i < n and text[i] in " \t\n\r":
            i += 1
        field = []
        if i < n and text[i] == '"':
            closed = False
            i += 1
            while i < n:
                ch = text[i]
                if ch == '"':
                    if i + 1 < n and text[i + 1] == '"':
                        field.append('"')
                        i += 2
                    else:
                        i += 1
                        closed = True
                        break
                else:
                    field.append(ch)
                    i += 1
            # skip whitespace after closing quote until pipe or end
            while i < n and text[i] in " \t\n\r":
                i += 1
            if i < n and text[i] != "|" and not closed:
                pass
            fields.append("".join(field))
        else:
            start = i
            while i < n and text[i] != "|":
                i += 1
            fields.append(text[start:i].strip())
        if i < n and text[i] == "|":
            i += 1
            if i >= n:
                fields.append("")
                break
            continue
        break
    return fields, closed


def is_skippable(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return True
    if stripped.startswith("#"):
        return True
    parts = [p.strip() for p in stripped.split("|")]
    if parts == HEADER:
        return True
    return False


def parse_amount(value: str) -> int:
    m = AMOUNT_RE.match(value.strip())
    if not m:
        raise ValueError(f"invalid amount: {value!r}")
    sign, whole, frac = m.groups()
    whole_digits = whole.replace(",", "")
    cents = int(whole_digits) * 100 + int(frac)
    return -cents if sign == "-" else cents


def parse_tags(value: str):
    tags = [t.strip() for t in value.split(",")]
    return sorted({t for t in tags if t})


def read_records(path: Path):
    text = normalize_text(path.read_text(encoding="utf-8"))
    lines = text.split("\n")
    idx = 0
    records = []
    while idx < len(lines):
        line = lines[idx]
        if is_skippable(line):
            idx += 1
            continue
        buf = line
        idx += 1
        fields, closed = split_fields(buf)
        while not closed and idx < len(lines):
            buf += "\n" + lines[idx]
            idx += 1
            fields, closed = split_fields(buf)
        if not closed:
            raise ValueError(f"unterminated quote in {path}")
        fields = (fields + ["", "", "", "", ""])[:5]
        rec_id, name, note, amount, tags = fields
        records.append(
            {
                "id": rec_id,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }
        )
    return records


def main():
    by_id = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        for record in read_records(path):
            by_id[record["id"]] = record
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    ordered = [by_id[k] for k in sorted(by_id)]
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for record in ordered:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
