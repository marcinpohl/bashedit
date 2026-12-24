import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER = ["id", "name", "note", "amount", "tags"]
AMOUNT_RE = re.compile(r"^(-?)\$?([0-9][0-9,]*)\.([0-9]{2})$")


def read_logical_records(text):
    records = []
    buf = []
    in_quotes = False
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < n and text[i + 1] == '"':
                    buf.append('""')
                    i += 2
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
                records.append("".join(buf))
                buf = []
            else:
                buf.append(ch)
        i += 1
    if buf or in_quotes:
        records.append("".join(buf))
    return records


def split_fields(line):
    fields = []
    buf = []
    in_quotes = False
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < n and line[i + 1] == '"':
                    buf.append('""')
                    i += 2
                    continue
                in_quotes = False
                buf.append(ch)
            else:
                buf.append(ch)
        else:
            if ch == '"':
                in_quotes = True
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
    value = raw.strip()
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        value = value[1:-1].replace('""', '"')
    return value


def parse_amount(raw):
    value = raw.strip()
    match = AMOUNT_RE.match(value)
    if not match:
        raise ValueError(f"Invalid amount: {raw!r}")
    sign, whole, frac = match.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac)
    return -cents if sign == "-" else cents


def parse_tags(raw):
    value = raw.strip()
    if not value:
        return []
    tags = {tag.strip() for tag in value.split(",")}
    tags.discard("")
    return sorted(tags)


def parse_record(line):
    raw_fields = split_fields(line)
    fields = [parse_field(f) for f in raw_fields]
    while len(fields) < 5:
        fields.append("")
    record = {
        "id": fields[0],
        "name": fields[1],
        "note": fields[2] if fields[2] else "",
        "amount_cents": parse_amount(fields[3]),
        "tags": parse_tags(fields[4]),
    }
    return record


def main():
    records_by_id = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        text = path.read_text(encoding="utf-8-sig")
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        for line in read_logical_records(text):
            stripped = line.strip()
            if not stripped:
                continue
            if line.lstrip().startswith("#"):
                continue
            fields = [parse_field(f) for f in split_fields(line)]
            while len(fields) < 5:
                fields.append("")
            if fields[:5] == HEADER:
                continue
            record = parse_record(line)
            records_by_id[record["id"]] = record

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as out:
        for record_id in sorted(records_by_id):
            out.write(json.dumps(records_by_id[record_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
