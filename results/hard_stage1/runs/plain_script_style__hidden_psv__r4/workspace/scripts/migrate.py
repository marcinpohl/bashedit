import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "out"
OUT_PATH = OUT_DIR / "records.jsonl"

HEADER_FIELDS = ["id", "name", "note", "amount", "tags"]
AMOUNT_RE = re.compile(r"^(-?)\$?([\d,]+)\.(\d{2})$")


def split_logical_records(text):
    records = []
    start = 0
    i = 0
    n = len(text)
    in_quotes = False
    while i < n:
        c = text[i]
        if in_quotes:
            if c == '"':
                if i + 1 < n and text[i + 1] == '"':
                    i += 2
                    continue
                in_quotes = False
            i += 1
            continue
        if c == '"':
            in_quotes = True
            i += 1
            continue
        if c == "\n":
            records.append(text[start:i])
            start = i + 1
            i += 1
            continue
        i += 1
    if start < n:
        records.append(text[start:])
    return records


def split_fields(record):
    fields = []
    i = 0
    n = len(record)
    while True:
        j = i
        while j < n and record[j] in " \t":
            j += 1
        if j < n and record[j] == '"':
            i = j + 1
            buf = []
            while i < n:
                c = record[i]
                if c == '"':
                    if i + 1 < n and record[i + 1] == '"':
                        buf.append('"')
                        i += 2
                        continue
                    i += 1
                    break
                buf.append(c)
                i += 1
            fields.append("".join(buf))
            while i < n and record[i] != "|":
                i += 1
        else:
            start = i
            while i < n and record[i] != "|":
                i += 1
            fields.append(record[start:i].strip())

        if i < n and record[i] == "|":
            i += 1
            if i == n:
                fields.append("")
                break
        else:
            break
    return fields


def parse_amount(value):
    value = value.strip()
    m = AMOUNT_RE.match(value)
    if not m:
        raise ValueError(f"invalid amount: {value!r}")
    sign, whole, frac = m.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac)
    return -cents if sign == "-" else cents


def parse_tags(value):
    if not value.strip():
        return []
    return sorted({tag.strip() for tag in value.split(",") if tag.strip()})


def parse_file(path):
    text = path.read_text(encoding="utf-8-sig")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    rows = []
    for record in split_logical_records(text):
        if not record.strip():
            continue
        if record.lstrip().startswith("#"):
            continue
        fields = split_fields(record)
        if [f.strip() for f in fields] == HEADER_FIELDS:
            continue
        if len(fields) != 5:
            raise ValueError(f"expected 5 fields in {path}: {record!r}")
        rid, name, note, amount, tags = fields
        rows.append(
            {
                "id": rid,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }
        )
    return rows


def main():
    by_id = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv")):
        for row in parse_file(path):
            by_id[row["id"]] = row

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for rid in sorted(by_id):
            f.write(json.dumps(by_id[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
