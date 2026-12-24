#!/usr/bin/env python3
"""Migrate data/batch_*.psv files into out/records.jsonl."""

from __future__ import annotations

import json
import re
from pathlib import Path

HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?(\d{1,3}(?:,\d{3})*|\d+)\.(\d{2})$")


def advance_quotes(text: str, in_quotes: bool) -> bool:
    """Return quote state after scanning text, honoring doubled quotes."""
    i = 0
    n = len(text)
    while i < n:
        if text[i] == '"':
            if in_quotes and i + 1 < n and text[i + 1] == '"':
                i += 2
                continue
            in_quotes = not in_quotes
        i += 1
    return in_quotes


def split_fields(record: str) -> list[str]:
    fields: list[str] = []
    start = 0
    in_quotes = False
    i = 0
    n = len(record)
    while i < n:
        ch = record[i]
        if ch == '"':
            if in_quotes and i + 1 < n and record[i + 1] == '"':
                i += 2
                continue
            in_quotes = not in_quotes
        elif ch == "|" and not in_quotes:
            fields.append(record[start:i])
            start = i + 1
        i += 1
    fields.append(record[start:])
    return fields


def parse_field(raw: str) -> str:
    raw = raw.strip()
    if '"' not in raw:
        return raw
    out: list[str] = []
    in_quotes = False
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if ch == '"':
            if in_quotes:
                if i + 1 < n and raw[i + 1] == '"':
                    out.append('"')
                    i += 2
                    continue
                in_quotes = False
            else:
                in_quotes = True
            i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def parse_amount(value: str) -> int:
    match = AMOUNT_RE.fullmatch(value.strip())
    if not match:
        raise ValueError(f"invalid amount: {value!r}")
    sign, whole, frac = match.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac)
    return -cents if sign == "-" else cents


def parse_tags(value: str) -> list[str]:
    tags = {tag.strip() for tag in value.split(",") if tag.strip()}
    return sorted(tags)


def parse_record(record: str) -> dict:
    raw_fields = split_fields(record)
    if len(raw_fields) != 5:
        raise ValueError(f"expected 5 fields, got {len(raw_fields)}: {record!r}")
    fields = [parse_field(raw) for raw in raw_fields]
    record_id, name, note, amount, tags = fields
    return {
        "id": record_id,
        "name": name,
        "note": note,
        "amount_cents": parse_amount(amount),
        "tags": parse_tags(tags),
    }


def is_header(line: str) -> bool:
    return " ".join(line.strip().split()) == HEADER


def read_records(path: Path) -> list[dict]:
    text = path.read_bytes().decode("utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n")
    lines = text.split("\n")

    records: list[dict] = []
    current: list[str] = []
    in_quotes = False

    for line in lines:
        if in_quotes:
            current.append(line)
            in_quotes = advance_quotes(line, in_quotes)
            if not in_quotes:
                records.append(parse_record("\n".join(current)))
                current = []
            continue

        stripped = line.strip()
        if not stripped or line.lstrip().startswith("#") or is_header(line):
            continue

        current = [line]
        in_quotes = advance_quotes(line, False)
        if not in_quotes:
            records.append(parse_record(line))
            current = []

    if in_quotes:
        raise ValueError(f"unterminated quoted field in {path}")
    return records


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    data_dir = root / "data"
    out_dir = root / "out"
    out_dir.mkdir(parents=True, exist_ok=True)

    latest: dict[str, dict] = {}
    for path in sorted(data_dir.glob("batch_*.psv"), key=lambda p: p.name):
        for record in read_records(path):
            latest[record["id"]] = record

    lines = [
        json.dumps(latest[record_id], ensure_ascii=False)
        for record_id in sorted(latest)
    ]
    output = "".join(line + "\n" for line in lines)
    with (out_dir / "records.jsonl").open(
        "w", encoding="utf-8", newline="\n"
    ) as handle:
        handle.write(output)


if __name__ == "__main__":
    main()
