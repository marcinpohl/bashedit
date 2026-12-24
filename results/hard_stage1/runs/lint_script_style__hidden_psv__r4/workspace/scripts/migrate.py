"""Migrate PSV batches into a sorted JSONL dataset."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUT_PATH = ROOT / "out" / "records.jsonl"

HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?([0-9][0-9,]*)(?:\.([0-9]{2}))$")


def read_logical_records(text: str) -> list[str]:
    """Split normalized text into records on newlines outside double quotes."""
    records: list[str] = []
    current: list[str] = []
    in_quotes = False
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
        else:
            if char == '"':
                in_quotes = True
                current.append(char)
            elif char == "\n":
                records.append("".join(current))
                current = []
            else:
                current.append(char)
        i += 1
    if current:
        records.append("".join(current))
    return records


def split_fields(record: str) -> list[str]:
    """Split a record on pipes outside quoted fields."""
    fields: list[str] = []
    current: list[str] = []
    in_quotes = False
    i = 0
    length = len(record)
    while i < length:
        char = record[i]
        if in_quotes:
            if char == '"':
                if i + 1 < length and record[i + 1] == '"':
                    current.append('""')
                    i += 2
                    continue
                in_quotes = False
            current.append(char)
        else:
            if char == '"':
                in_quotes = True
                current.append(char)
            elif char == "|":
                fields.append("".join(current))
                current = []
            else:
                current.append(char)
        i += 1
    fields.append("".join(current))
    return fields


def clean_field(raw: str) -> str:
    """Trim a field and unquote it when wrapped in double quotes."""
    stripped = raw.strip()
    if len(stripped) >= 2 and stripped[0] == '"' and stripped[-1] == '"':
        return stripped[1:-1].replace('""', '"')
    return stripped


def parse_amount(raw: str) -> int:
    """Convert an amount string to integer cents."""
    value = raw.strip()
    match = AMOUNT_RE.fullmatch(value)
    if match is None:
        raise ValueError(f"invalid amount: {raw!r}")
    sign = -1 if match.group(1) == "-" else 1
    whole = match.group(2).replace(",", "")
    cents = int(match.group(3))
    return sign * (int(whole) * 100 + cents)


def parse_tags(raw: str) -> list[str]:
    """Parse comma-separated tags, trimmed, deduplicated, and sorted."""
    value = raw.strip()
    if not value:
        return []
    tags = {tag.strip() for tag in value.split(",") if tag.strip()}
    return sorted(tags)


def parse_record(record: str) -> dict:
    """Parse one logical PSV record into an output object."""
    fields = [clean_field(field) for field in split_fields(record)]
    if len(fields) != 5:
        raise ValueError(f"expected 5 fields, got {len(fields)}: {record!r}")
    record_id, name, note, amount, tags = fields
    return {
        "id": record_id,
        "name": name,
        "note": note,
        "amount_cents": parse_amount(amount),
        "tags": parse_tags(tags),
    }


def is_ignored_record(record: str) -> bool:
    """Return True for blank, comment, and header logical records."""
    stripped = record.strip()
    if not stripped or stripped.startswith("#"):
        return True
    if stripped == HEADER:
        return True
    fields = [clean_field(field) for field in split_fields(record)]
    return fields == ["id", "name", "note", "amount", "tags"]


def main() -> None:
    records_by_id: dict[str, dict] = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv")):
        text = path.read_bytes().decode("utf-8-sig")
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        for record in read_logical_records(text):
            if is_ignored_record(record):
                continue
            parsed = parse_record(record)
            records_by_id[parsed["id"]] = parsed

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8", newline="\n") as output:
        for record_id in sorted(records_by_id):
            output.write(
                json.dumps(records_by_id[record_id], ensure_ascii=False) + "\n"
            )


if __name__ == "__main__":
    main()
