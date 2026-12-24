"""Migrate pipe-delimited batch files into out/records.jsonl."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^-?\$?[0-9][0-9,]*(?:\.[0-9]{2})?$")


def read_logical_records(path: Path) -> list[str]:
    """Read a PSV file and return quote-aware logical records."""
    text = path.read_bytes().decode("utf-8")
    text = text.removeprefix("\ufeff")
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    records: list[str] = []
    buf: list[str] = []
    in_quote = False
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            if in_quote and i + 1 < n and text[i + 1] == '"':
                buf.append('""')
                i += 2
                continue
            in_quote = not in_quote
            buf.append(ch)
        elif ch == "\n" and not in_quote:
            records.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    if buf:
        records.append("".join(buf))
    return records


def split_fields(record: str) -> list[str]:
    """Split a logical record on unquoted pipes and decode each field."""
    raw_fields: list[str] = []
    buf: list[str] = []
    in_quote = False
    i = 0
    n = len(record)
    while i < n:
        ch = record[i]
        if ch == '"':
            if in_quote and i + 1 < n and record[i + 1] == '"':
                buf.append('""')
                i += 2
                continue
            in_quote = not in_quote
            buf.append(ch)
        elif ch == "|" and not in_quote:
            raw_fields.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    raw_fields.append("".join(buf))

    fields: list[str] = []
    for raw in raw_fields:
        stripped = raw.strip()
        if len(stripped) >= 2 and stripped.startswith('"') and stripped.endswith('"'):
            fields.append(stripped[1:-1].replace('""', '"'))
        else:
            fields.append(stripped)
    return fields


def parse_amount(value: str) -> int:
    value = value.strip()
    if not AMOUNT_RE.match(value):
        raise ValueError(f"invalid amount: {value!r}")
    sign = -1 if value.startswith("-") else 1
    value = value.removeprefix("-")
    value = value.removeprefix("$")
    if "." in value:
        whole, frac = value.split(".", 1)
    else:
        whole, frac = value, "00"
    whole = whole.replace(",", "")
    cents = int(whole) * 100 + int(frac)
    return sign * cents


def parse_tags(value: str) -> list[str]:
    tags = [tag.strip() for tag in value.split(",")]
    tags = [tag for tag in tags if tag]
    return sorted(set(tags))


def parse_file(path: Path) -> list[tuple[str, dict[str, object]]]:
    results: list[tuple[str, dict[str, object]]] = []
    for record in read_logical_records(path):
        stripped = record.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            continue
        if stripped == HEADER:
            continue
        fields = split_fields(record)
        if len(fields) != 5:
            raise ValueError(
                f"{path}: expected 5 fields, got {len(fields)}: {record!r}"
            )
        rec_id, name, note, amount, tags = fields
        results.append(
            (
                rec_id,
                {
                    "id": rec_id,
                    "name": name,
                    "note": note,
                    "amount_cents": parse_amount(amount),
                    "tags": parse_tags(tags),
                },
            )
        )
    return results


def main() -> None:
    records: dict[str, dict[str, object]] = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv")):
        for rec_id, record in parse_file(path):
            records[rec_id] = record

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for rec_id in sorted(records):
            fh.write(json.dumps(records[rec_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
