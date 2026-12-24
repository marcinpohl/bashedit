#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = "id | name | note | amount | tags"


def parse_amount(value):
    s = value.strip()
    negative = s.startswith("-")
    if negative:
        s = s[1:]
    if s.startswith("$"):
        s = s[1:]
    s = s.replace(",", "")
    whole, frac = s.split(".")
    if len(frac) != 2:
        raise ValueError(f"invalid amount: {value!r}")
    cents = int(whole) * 100 + int(frac)
    return -cents if negative else cents


def parse_tags(value):
    s = value.strip()
    if not s:
        return []
    return sorted({part.strip() for part in s.split(",") if part.strip()})


def parse_records(text):
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    n = len(text)
    i = 0

    while i < n:
        line_end = text.find("\n", i)
        if line_end == -1:
            line_end = n
        line = text[i:line_end]
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped == HEADER:
            i = line_end + 1
            continue

        fields = []
        for field_index in range(5):
            while i < n and text[i] in " \t":
                i += 1
            if i < n and text[i] == '"':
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
                fields.append("".join(buf))
                while i < n and text[i] in " \t":
                    i += 1
            else:
                start = i
                while i < n and text[i] not in "|\n":
                    i += 1
                fields.append(text[start:i].strip())

            if field_index < 4:
                if i < n and text[i] == "|":
                    i += 1
                else:
                    while i < n and text[i] != "\n":
                        i += 1
            else:
                while i < n and text[i] != "\n":
                    i += 1

        if i < n and text[i] == "\n":
            i += 1

        while len(fields) < 5:
            fields.append("")
        rec_id, name, note, amount, tags = fields
        yield {
            "id": rec_id,
            "name": name,
            "note": note,
            "amount_cents": parse_amount(amount),
            "tags": parse_tags(tags),
        }


def main():
    records_by_id = {}
    for path in sorted((ROOT / "data").glob("batch_*.psv")):
        text = path.read_text(encoding="utf-8")
        for record in parse_records(text):
            records_by_id[record["id"]] = record

    out_dir = ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "records.jsonl"
    with out_path.open("w", encoding="utf-8", newline="\n") as fh:
        for rec_id in sorted(records_by_id):
            fh.write(json.dumps(records_by_id[rec_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
