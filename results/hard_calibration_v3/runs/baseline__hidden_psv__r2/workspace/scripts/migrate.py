import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?([0-9][0-9,]*)\.([0-9]{2})$")


def parse_amount(field):
    value = field.strip()
    m = AMOUNT_RE.match(value)
    if not m:
        raise ValueError(f"invalid amount: {value!r}")
    sign = -1 if m.group(1) == "-" else 1
    dollars = int(m.group(2).replace(",", ""))
    cents = int(m.group(3))
    return sign * (dollars * 100 + cents)


def parse_record(text, pos):
    fields = []
    n = len(text)
    for field_index in range(5):
        while pos < n and text[pos] in " \t":
            pos += 1
        if pos < n and text[pos] == '"':
            pos += 1
            chars = []
            while pos < n:
                ch = text[pos]
                if ch == '"':
                    if pos + 1 < n and text[pos + 1] == '"':
                        chars.append('"')
                        pos += 2
                    else:
                        pos += 1
                        break
                else:
                    chars.append(ch)
                    pos += 1
            value = "".join(chars)
            while pos < n and text[pos] in " \t":
                pos += 1
        else:
            start = pos
            while pos < n and text[pos] not in "|\n":
                pos += 1
            value = text[start:pos].strip()
        fields.append(value)
        if field_index < 4:
            if pos < n and text[pos] == "|":
                pos += 1
            elif pos < n and text[pos] == "\n":
                pos += 1
                # Malformed short row: remaining fields are empty.
                fields.extend([""] * (4 - field_index))
                return fields, pos
            else:
                fields.extend([""] * (4 - field_index))
                return fields, pos
    if pos < n and text[pos] == "\n":
        pos += 1
    return fields, pos


def parse_file(path):
    text = path.read_text(encoding="utf-8-sig")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    records = []
    pos = 0
    n = len(text)
    while pos < n:
        line_end = text.find("\n", pos)
        if line_end == -1:
            line_end = n
        line = text[pos:line_end]
        stripped = line.strip()
        if stripped == "" or stripped.startswith("#") or stripped == HEADER:
            pos = line_end + 1 if line_end < n else n
            continue
        fields, pos = parse_record(text, pos)
        records.append(fields)
    return records


def parse_tags(field):
    return sorted({tag.strip() for tag in field.split(",") if tag.strip()})


def main():
    by_id = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        for fields in parse_file(path):
            id_, name, note, amount, tags = fields
            by_id[id_] = {
                "id": id_,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for id_ in sorted(by_id):
            f.write(json.dumps(by_id[id_], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
