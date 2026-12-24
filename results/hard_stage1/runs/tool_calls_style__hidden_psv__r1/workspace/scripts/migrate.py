import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?([0-9][0-9,]*)(?:\.([0-9]{2}))?$")


def read_logical_records(path):
    text = path.read_text(encoding="utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    records = []
    pos = 0
    length = len(text)
    while pos < length:
        line_end = text.find("\n", pos)
        if line_end == -1:
            line_end = length
        physical_line = text[pos:line_end]
        stripped = physical_line.strip()
        if (
            not stripped
            or physical_line.lstrip().startswith("#")
            or stripped == HEADER
        ):
            pos = line_end + 1
            continue

        buf = []
        in_quotes = False
        i = pos
        while i < length:
            c = text[i]
            if in_quotes:
                if c == '"':
                    if i + 1 < length and text[i + 1] == '"':
                        buf.append('""')
                        i += 2
                        continue
                    in_quotes = False
                buf.append(c)
                i += 1
            else:
                if c == '"':
                    in_quotes = True
                    buf.append(c)
                    i += 1
                elif c == "\n":
                    break
                else:
                    buf.append(c)
                    i += 1
        records.append("".join(buf))
        pos = i + 1 if i < length else length
    return records


def split_fields(record):
    fields = []
    buf = []
    in_quotes = False
    i = 0
    length = len(record)
    while i < length:
        c = record[i]
        if in_quotes:
            if c == '"':
                if i + 1 < length and record[i + 1] == '"':
                    buf.append('""')
                    i += 2
                    continue
                in_quotes = False
            buf.append(c)
            i += 1
        else:
            if c == '"':
                in_quotes = True
                buf.append(c)
            elif c == "|":
                fields.append("".join(buf))
                buf = []
            else:
                buf.append(c)
            i += 1
    fields.append("".join(buf))
    return fields


def parse_field(raw):
    value = raw.strip()
    if len(value) >= 2 and value.startswith('"') and value.endswith('"'):
        return value[1:-1].replace('""', '"')
    return value


def parse_amount(raw):
    value = raw.strip()
    match = AMOUNT_RE.match(value)
    if not match:
        raise ValueError(f"invalid amount: {raw!r}")
    sign, dollars, cents = match.groups()
    amount_cents = int(dollars.replace(",", "")) * 100 + int(cents or "0")
    return -amount_cents if sign == "-" else amount_cents


def parse_tags(raw):
    tags = set()
    for part in raw.split(","):
        tag = part.strip()
        if tag:
            tags.add(tag)
    return sorted(tags)


def parse_record(record):
    fields = split_fields(record)
    if len(fields) < 5:
        fields.extend([""] * (5 - len(fields)))
    values = [parse_field(field) for field in fields[:5]]
    record_id, name, note, amount, tags = values
    return {
        "id": record_id,
        "name": name,
        "note": note,
        "amount_cents": parse_amount(amount),
        "tags": parse_tags(tags),
    }


def main():
    records = {}
    for path in sorted((ROOT / "data").glob("batch_*.psv")):
        for logical_record in read_logical_records(path):
            record = parse_record(logical_record)
            records[record["id"]] = record

    out_dir = ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "records.jsonl"
    with out_path.open("w", encoding="utf-8", newline="\n") as handle:
        for record_id in sorted(records):
            handle.write(json.dumps(records[record_id]) + "\n")


if __name__ == "__main__":
    main()
