#!/usr/bin/env python3
import json
import re
from pathlib import Path

HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-)?\$?([0-9][0-9,]*)(\.[0-9]{2})$")


def parse_amount(value):
    value = value.strip()
    m = AMOUNT_RE.match(value)
    if not m:
        raise ValueError(f"Invalid amount: {value!r}")
    sign = -1 if m.group(1) else 1
    whole = int(m.group(2).replace(",", ""))
    cents = int(m.group(3)[1:])
    return sign * (whole * 100 + cents)


def parse_record(text, i):
    n = len(text)
    fields = []
    while True:
        while i < n and text[i] in " \t":
            i += 1
        if i < n and text[i] == '"':
            i += 1
            buf = []
            while i < n:
                c = text[i]
                if c == '"':
                    if i + 1 < n and text[i + 1] == '"':
                        buf.append('"')
                        i += 2
                        continue
                    i += 1
                    break
                buf.append(c)
                i += 1
            while i < n and text[i] in " \t":
                i += 1
            fields.append("".join(buf))
        else:
            start = i
            while i < n and text[i] not in "|\n":
                i += 1
            fields.append(text[start:i].strip())
        if i < n and text[i] == "|":
            i += 1
            continue
        if i < n and text[i] == "\n":
            i += 1
            break
        break
    return fields, i


def parse_file(path):
    raw = Path(path).read_text(encoding="utf-8")
    if raw.startswith("\ufeff"):
        raw = raw[1:]
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    n = len(text)
    i = 0
    records = []
    while i < n:
        line_end = text.find("\n", i)
        if line_end == -1:
            line_end = n
        line = text[i:line_end]
        stripped = line.strip()
        if not stripped or line.lstrip().startswith("#") or stripped == HEADER:
            i = line_end + 1 if line_end < n else n
            continue
        fields, i = parse_record(text, i)
        fields += [""] * (5 - len(fields))
        rid = fields[0].strip() if not fields[0] else fields[0]
        # id/name/note are already trimmed by parser for unquoted and kept for quoted
        rid = fields[0]
        name = fields[1]
        note = fields[2] if fields[2] != "" else ""
        amount_cents = parse_amount(fields[3])
        tags_raw = fields[4]
        tags = sorted({tag.strip() for tag in tags_raw.split(",") if tag.strip()})
        records.append(
            {
                "id": rid,
                "name": name,
                "note": note,
                "amount_cents": amount_cents,
                "tags": tags,
            }
        )
    return records


def main():
    root = Path(__file__).resolve().parent.parent
    by_id = {}
    for path in sorted((root / "data").glob("batch_*.psv"), key=lambda p: p.name):
        for record in parse_file(path):
            by_id[record["id"]] = record
    out_dir = root / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "records.jsonl"
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        for rid in sorted(by_id):
            f.write(json.dumps(by_id[rid], ensure_ascii=False, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
