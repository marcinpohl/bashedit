import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"

HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?([0-9][0-9,]*)\.([0-9]{2})$")


def normalize_text(raw):
    text = raw.decode("utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def scan_line_quote_state(line, in_quotes):
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < n and line[i + 1] == '"':
                    i += 2
                    continue
                in_quotes = False
        else:
            if ch == '"':
                in_quotes = True
        i += 1
    return in_quotes


def iter_logical_records(text):
    lines = text.split("\n")
    i = 0
    total = len(lines)
    while i < total:
        line = lines[i]
        stripped = line.strip()
        if stripped == "" or stripped.startswith("#") or stripped == HEADER:
            i += 1
            continue
        record_lines = [line]
        in_quotes = scan_line_quote_state(line, False)
        i += 1
        while in_quotes and i < total:
            record_lines.append(lines[i])
            in_quotes = scan_line_quote_state(lines[i], in_quotes)
            i += 1
        yield "\n".join(record_lines)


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
                cur.append('"')
                in_quotes = False
            else:
                cur.append(ch)
        else:
            if ch == '"':
                cur.append('"')
                in_quotes = True
            elif ch == "|":
                fields.append("".join(cur))
                cur = []
            else:
                cur.append(ch)
        i += 1
    fields.append("".join(cur))
    return fields


def parse_field(raw):
    trimmed = raw.strip()
    if len(trimmed) >= 2 and trimmed.startswith('"') and trimmed.endswith('"'):
        inner = trimmed[1:-1]
        return inner.replace('""', '"')
    return trimmed


def parse_amount_cents(raw):
    value = raw.strip()
    match = AMOUNT_RE.match(value)
    if not match:
        raise ValueError("Invalid amount: {!r}".format(raw))
    sign, whole, frac = match.groups()
    cents = int(whole.replace(",", "")) * 100 + int(frac)
    return -cents if sign == "-" else cents


def parse_tags(raw):
    value = raw.strip()
    if not value:
        return []
    return sorted({tag.strip() for tag in value.split(",") if tag.strip()})


def parse_record(record):
    fields = split_fields(record)
    while len(fields) < 5:
        fields.append("")
    id_, name, note, amount, tags = fields[:5]
    return {
        "id": parse_field(id_),
        "name": parse_field(name),
        "note": parse_field(note),
        "amount_cents": parse_amount_cents(amount),
        "tags": parse_tags(parse_field(tags)),
    }


def main():
    by_id = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        text = normalize_text(path.read_bytes())
        for record in iter_logical_records(text):
            parsed = parse_record(record)
            by_id[parsed["id"]] = parsed

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for id_ in sorted(by_id):
            fh.write(json.dumps(by_id[id_], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
