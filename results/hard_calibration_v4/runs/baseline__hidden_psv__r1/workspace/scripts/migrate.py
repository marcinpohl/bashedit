#!/usr/bin/env python3
"""Parse data/batch_*.psv files and write out/records.jsonl."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = "id | name | note | amount | tags"


def parse_records(text):
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    records = []
    i = 0
    n = len(text)
    while i < n:
        line_end = text.find("\n", i)
        if line_end == -1:
            line_end = n
        stripped = text[i:line_end].strip()
        if stripped == "" or stripped.startswith("#") or stripped == HEADER:
            i = line_end + 1 if line_end < n else n
            continue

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
                        else:
                            i += 1
                            break
                    else:
                        buf.append(c)
                        i += 1
                fields.append("".join(buf))
                while i < n and text[i] in " \t":
                    i += 1
            else:
                buf = []
                while i < n and text[i] not in "|\n":
                    buf.append(text[i])
                    i += 1
                fields.append("".join(buf).strip())

            if i < n and text[i] == "|":
                i += 1
                continue
            if i < n and text[i] == "\n":
                i += 1
            break

        records.append(fields)
    return records


def parse_amount(raw):
    s = raw.strip()
    negative = False
    if s.startswith("-"):
        negative = True
        s = s[1:]
    if s.startswith("$"):
        s = s[1:]
    s = s.replace(",", "")
    whole, frac = s.split(".")
    value = int(whole) * 100 + int(frac)
    return -value if negative else value


def parse_tags(raw):
    tags = {t.strip() for t in raw.split(",") if t.strip()}
    return sorted(tags)


def main():
    by_id = {}
    for path in sorted((ROOT / "data").glob("batch_*.psv")):
        text = path.read_text(encoding="utf-8")
        for fields in parse_records(text):
            fields += [""] * (5 - len(fields))
            rid, name, note, amount, tags = fields[:5]
            by_id[rid] = {
                "id": rid,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }

    out_dir = ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "records.jsonl"
    with out_path.open("w", encoding="utf-8", newline="\n") as fh:
        for rid in sorted(by_id):
            fh.write(json.dumps(by_id[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
