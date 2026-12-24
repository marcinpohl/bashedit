"""Migrate pipe-delimited batch files into a sorted JSONL dataset."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = ["id", "name", "note", "amount", "tags"]
AMOUNT_RE = re.compile(r"^(-?)\$?([\d,]+)\.(\d{2})$")


def split_records(text: str) -> list[str]:
    """Split normalized text into logical records, respecting quoted fields."""
    records: list[str] = []
    current: list[str] = []
    in_quotes = False
    at_field_start = True
    i = 0
    length = len(text)

    while i < length:
        char = text[i]
        if in_quotes:
            if char == '"':
                if i + 1 < length and text[i + 1] == '"':
                    current.append('""')
                    i += 2
                    continue
                in_quotes = False
                current.append(char)
                i += 1
                continue
            current.append(char)
            i += 1
            continue

        if char == '"' and at_field_start:
            in_quotes = True
            at_field_start = False
            current.append(char)
        elif char == "\n":
            records.append("".join(current))
            current = []
            at_field_start = True
        elif char == "|":
            at_field_start = True
            current.append(char)
        else:
            if not char.isspace():
                at_field_start = False
            current.append(char)
        i += 1

    if current:
        records.append("".join(current))
    return records


def parse_fields(record: str) -> list[str]:
    """Parse pipe-delimited fields from one logical record."""
    fields: list[str] = []
    n = len(record)
    i = 0

    while True:
        while i < n and record[i].isspace():
            i += 1

        if i < n and record[i] == '"':
            i += 1
            value: list[str] = []
            while i < n:
                if record[i] == '"':
                    if i + 1 < n and record[i + 1] == '"':
                        value.append('"')
                        i += 2
                    else:
                        i += 1
                        break
                else:
                    value.append(record[i])
                    i += 1
            while i < n and record[i] != "|":
                i += 1
            fields.append("".join(value))
        else:
            value = []
            while i < n and record[i] != "|":
                value.append(record[i])
                i += 1
            fields.append("".join(value).strip())

        if i < n and record[i] == "|":
            i += 1
            if i >= n:
                fields.append("")
                break
            continue
        break

    return fields


def parse_amount(value: str) -> int:
    """Convert an amount string to integer cents."""
    match = AMOUNT_RE.match(value.strip())
    if not match:
        raise ValueError(f"invalid amount: {value!r}")
    sign_text, whole_text, cents_text = match.groups()
    whole = int(whole_text.replace(",", ""))
    cents = whole * 100 + int(cents_text)
    if sign_text == "-":
        cents = -cents
    return cents


def parse_tags(value: str) -> list[str]:
    """Split, trim, deduplicate, and sort comma-separated tags."""
    tags = {tag.strip() for tag in value.split(",") if tag.strip()}
    return sorted(tags)


def main() -> None:
    records: dict[str, dict[str, object]] = {}
    data_dir = ROOT / "data"

    for path in sorted(data_dir.glob("batch_*.psv")):
        raw_bytes = path.read_bytes()
        text = raw_bytes.decode("utf-8-sig")
        text = text.replace("\r\n", "\n")

        for raw_record in split_records(text):
            if not raw_record.strip():
                continue
            first_non_space = raw_record.lstrip()[:1]
            if first_non_space == "#":
                continue

            fields = parse_fields(raw_record)
            if len(fields) < 5:
                fields.extend([""] * (5 - len(fields)))
            if fields[:5] == HEADER:
                continue

            record_id, name, note, amount_text, tags_text = fields[:5]
            record = {
                "id": record_id,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount_text),
                "tags": parse_tags(tags_text),
            }
            records[record_id] = record

    out_dir = ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    output_path = out_dir / "records.jsonl"
    with output_path.open("w", encoding="utf-8", newline="\n") as handle:
        for record_id in sorted(records):
            handle.write(json.dumps(records[record_id], ensure_ascii=False))
            handle.write("\n")


if __name__ == "__main__":
    main()
