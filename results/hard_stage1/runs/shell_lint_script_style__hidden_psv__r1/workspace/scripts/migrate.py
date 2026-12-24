import json
import re
from pathlib import Path


AMOUNT_RE = re.compile(r"^(-)?\$?([0-9][0-9,]*)\.([0-9]{2})$")
HEADER = ["id", "name", "note", "amount", "tags"]


def line_quote_state(line, in_quotes):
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
        elif ch == '"':
            in_quotes = True
        i += 1
    return in_quotes


def split_fields(record):
    fields = []
    start = 0
    in_quotes = False
    i = 0
    n = len(record)
    while i < n:
        ch = record[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < n and record[i + 1] == '"':
                    i += 2
                    continue
                in_quotes = False
            i += 1
            continue
        if ch == '"':
            in_quotes = True
            i += 1
            continue
        if ch == "|":
            fields.append(record[start:i])
            start = i + 1
        i += 1
    fields.append(record[start:])
    return fields


def parse_field(raw):
    s = raw.strip()
    if not s.startswith('"'):
        return s
    out = []
    i = 1
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == '"':
            if i + 1 < n and s[i + 1] == '"':
                out.append('"')
                i += 2
                continue
            break
        out.append(ch)
        i += 1
    return "".join(out)


def parse_amount(raw):
    s = raw.strip()
    match = AMOUNT_RE.match(s)
    if not match:
        raise ValueError(f"invalid amount: {raw!r}")
    sign = -1 if match.group(1) else 1
    whole = int(match.group(2).replace(",", ""))
    cents = int(match.group(3))
    return sign * (whole * 100 + cents)


def parse_tags(raw):
    tags = []
    seen = set()
    for part in raw.split(","):
        tag = part.strip()
        if tag and tag not in seen:
            seen.add(tag)
            tags.append(tag)
    tags.sort()
    return tags


def iter_records(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    buf = []
    in_quotes = False
    for line in lines:
        if not in_quotes:
            if not buf:
                stripped = line.strip()
                if not stripped or line.lstrip().startswith("#"):
                    continue
                if stripped == "id | name | note | amount | tags":
                    continue
            buf = [line]
            in_quotes = line_quote_state(line, False)
            if in_quotes:
                continue
            yield "\n".join(buf)
            buf = []
        else:
            buf.append(line)
            in_quotes = line_quote_state(line, True)
            if not in_quotes:
                yield "\n".join(buf)
                buf = []
    if buf:
        yield "\n".join(buf)


def main():
    root = Path(__file__).resolve().parent.parent
    data_dir = root / "data"
    out_path = root / "out" / "records.jsonl"

    records = {}
    for path in sorted(data_dir.glob("batch_*.psv"), key=lambda p: p.name):
        text = path.read_text(encoding="utf-8-sig")
        for record in iter_records(text):
            fields = split_fields(record)
            if len(fields) < 5:
                fields += [""] * (5 - len(fields))
            values = [parse_field(f) for f in fields[:5]]
            if values == HEADER:
                continue
            id_, name, note, amount, tags = values
            records[id_] = {
                "id": id_,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="\n") as fh:
        for id_ in sorted(records):
            fh.write(json.dumps(records[id_], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
