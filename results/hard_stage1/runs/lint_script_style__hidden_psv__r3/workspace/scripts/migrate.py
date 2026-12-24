"""Migrate pipe-separated batch files into a JSONL records file."""

import json
import re
from pathlib import Path

HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?([\d,]+)\.(\d{2})$")


def logical_records(text: str) -> list[str]:
    """Split normalized text into logical records, handling quoted newlines."""
    i = 0
    n = len(text)
    records: list[str] = []
    while i < n:
        line_end = text.find("\n", i)
        if line_end == -1:
            line_end = n
        stripped = text[i:line_end].strip()
        if not stripped or stripped.startswith("#") or stripped == HEADER:
            i = line_end + 1 if line_end < n else n
            continue

        buf: list[str] = []
        in_quote = False
        while i < n:
            char = text[i]
            if char == '"':
                if not in_quote:
                    in_quote = True
                    buf.append(char)
                    i += 1
                elif i + 1 < n and text[i + 1] == '"':
                    buf.append('""')
                    i += 2
                else:
                    in_quote = False
                    buf.append(char)
                    i += 1
            elif char == "\n" and not in_quote:
                i += 1
                break
            else:
                buf.append(char)
                i += 1
        records.append("".join(buf))
    return records


def split_fields(record: str) -> list[str]:
    """Split a record on pipes that are outside double-quoted values."""
    fields: list[str] = []
    buf: list[str] = []
    in_quote = False
    i = 0
    n = len(record)
    while i < n:
        char = record[i]
        if char == '"':
            if not in_quote:
                in_quote = True
                buf.append(char)
                i += 1
            elif i + 1 < n and record[i + 1] == '"':
                buf.append('""')
                i += 2
            else:
                in_quote = False
                buf.append(char)
                i += 1
        elif char == "|" and not in_quote:
            fields.append("".join(buf))
            buf = []
            i += 1
        else:
            buf.append(char)
            i += 1
    fields.append("".join(buf))
    return fields


def parse_field(raw: str) -> str:
    """Unquote one field, trimming whitespace outside the quotes."""
    value = raw.strip()
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        return value[1:-1].replace('""', '"')
    return value


def parse_amount(raw: str) -> int:
    """Convert a formatted amount to integer cents."""
    match = AMOUNT_RE.match(raw.strip())
    if match is None:
        raise ValueError(f"invalid amount: {raw!r}")
    sign_text, whole_text, cents_text = match.groups()
    whole = int(whole_text.replace(",", ""))
    cents = whole * 100 + int(cents_text)
    return -cents if sign_text == "-" else cents


def parse_tags(raw: str) -> list[str]:
    """Normalize comma-separated tags."""
    return sorted({tag.strip() for tag in raw.split(",") if tag.strip()})


def convert_record(record: str) -> dict[str, object]:
    """Convert one raw logical record to an output dictionary."""
    fields = split_fields(record)
    if len(fields) != 5:
        raise ValueError(f"expected 5 fields, got {len(fields)}: {record!r}")
    rec_id, name, note, amount, tags = (parse_field(field) for field in fields)
    return {
        "id": rec_id,
        "name": name,
        "note": note,
        "amount_cents": parse_amount(amount),
        "tags": parse_tags(tags),
    }


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    records: dict[str, dict[str, object]] = {}
    for path in sorted((root / "data").glob("batch_*.psv")):
        text = path.read_text(encoding="utf-8-sig")
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        for record in logical_records(text):
            parsed = convert_record(record)
            records[str(parsed["id"])] = parsed

    out_dir = root / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    output_path = out_dir / "records.jsonl"
    with output_path.open("w", encoding="utf-8", newline="\n") as handle:
        for rec_id in sorted(records):
            handle.write(json.dumps(records[rec_id]) + "\n")


if __name__ == "__main__":
    main()
