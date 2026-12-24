import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-)?\$?([0-9][0-9,]*|0)\.([0-9]{2})$")


def is_blank(line):
    return line.strip() == ""


def is_comment(line):
    return line.lstrip().startswith("#")


def is_header(line):
    return line.strip() == HEADER


def parse_record(text, i, n):
    """Parse one logical record starting at i. Returns (fields, next_i)."""
    fields = []
    while True:
        # Skip spaces/tabs at field start (not newlines, which terminate record)
        while i < n and text[i] in " \t":
            i += 1
        if i < n and text[i] == '"':
            # Quoted field
            i += 1
            buf = []
            while i < n:
                ch = text[i]
                if ch == '"':
                    if i + 1 < n and text[i + 1] == '"':
                        buf.append('"')
                        i += 2
                    else:
                        i += 1
                        break
                else:
                    buf.append(ch)
                    i += 1
            value = "".join(buf)
            # Skip trailing spaces/tabs outside closing quote
            while i < n and text[i] in " \t":
                i += 1
        else:
            # Unquoted field: read to pipe or newline
            start = i
            while i < n and text[i] not in "|\n":
                i += 1
            value = text[start:i].rstrip(" \t")

        fields.append(value)

        if i < n and text[i] == "|":
            i += 1
            continue
        # End of record
        if i < n and text[i] == "\n":
            i += 1
        break

    while len(fields) < 5:
        fields.append("")
    return fields[:5], i


def parse_amount(s):
    s = s.strip()
    m = AMOUNT_RE.match(s)
    if not m:
        raise ValueError(f"invalid amount: {s!r}")
    neg = bool(m.group(1))
    dollars = int(m.group(2).replace(",", ""))
    cents = int(m.group(3))
    total = dollars * 100 + cents
    return -total if neg else total


def parse_tags(s):
    if not s.strip():
        return []
    tags = []
    for part in s.split(","):
        t = part.strip()
        if t and t not in tags:
            tags.append(t)
    return sorted(tags)


def parse_file(path):
    text = path.read_text(encoding="utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n")
    records = []
    i = 0
    n = len(text)
    while i < n:
        line_end = text.find("\n", i)
        if line_end == -1:
            line_end = n
        line = text[i:line_end]
        if is_blank(line) or is_comment(line) or is_header(line):
            i = line_end + 1 if line_end < n else n
            continue
        fields, i = parse_record(text, i, n)
        rid, name, note, amount, tags = fields
        record = {
            "id": rid,
            "name": name,
            "note": "" if note == "" else note,
            "amount_cents": parse_amount(amount),
            "tags": parse_tags(tags),
        }
        records.append(record)
    return records


def main():
    by_id = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        for record in parse_file(path):
            by_id[record["id"]] = record

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for rid in sorted(by_id):
            f.write(json.dumps(by_id[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
