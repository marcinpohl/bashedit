#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(
    r"^(?P<sign>-)?\$?(?P<num>\d{1,3}(?:,\d{3})+|\d+)\.(?P<cents>\d{2})$"
)


def parse_amount(raw: str) -> int:
    m = AMOUNT_RE.fullmatch(raw)
    if not m:
        raise ValueError(f"invalid amount: {raw!r}")
    num = int(m.group("num").replace(",", ""))
    cents = num * 100 + int(m.group("cents"))
    return -cents if m.group("sign") else cents


def parse_tags(raw: str) -> list[str]:
    return sorted({tag.strip() for tag in raw.split(",") if tag.strip()})


def split_fields(record: str) -> list[str]:
    """Split a logical record on '|' outside double-quoted fields."""
    fields: list[str] = []
    i = 0
    n = len(record)
    while True:
        start = i
        while start < n and record[start] in " \t":
            start += 1
        if start < n and record[start] == '"':
            # Quoted field: preserve inner whitespace, decode "" -> ".
            j = start + 1
            chars: list[str] = []
            while j < n:
                c = record[j]
                if c == '"':
                    if j + 1 < n and record[j + 1] == '"':
                        chars.append('"')
                        j += 2
                        continue
                    j += 1
                    break
                chars.append(c)
                j += 1
            fields.append("".join(chars))
            i = j
            while i < n and record[i] != "|":
                i += 1
        else:
            while i < n and record[i] != "|":
                i += 1
            fields.append(record[start:i].strip())
        if i < n and record[i] == "|":
            i += 1
            continue
        break
    return fields


def parse_record(record: str) -> dict:
    fields = split_fields(record)
    if len(fields) != 5:
        raise ValueError(f"expected 5 fields, got {len(fields)}: {record!r}")
    id_, name, note, amount, tags = fields
    return {
        "id": id_,
        "name": name,
        "note": note or "",
        "amount_cents": parse_amount(amount),
        "tags": parse_tags(tags),
    }


def parse_file_text(raw: bytes) -> str:
    text = raw.decode("utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _skip_classified(text: str, pos: int) -> int:
    """Skip blank, comment, and header physical lines starting at pos."""
    n = len(text)
    while pos < n:
        line_end = text.find("\n", pos)
        if line_end == -1:
            line_end = n
        line = text[pos:line_end]
        stripped = line.lstrip()
        if stripped == "" or stripped.startswith("#") or line.rstrip() == HEADER:
            pos = line_end + 1 if line_end < n else n
            continue
        break
    return pos


def logical_records(text: str):
    """Yield logical records; quoted fields may span physical lines."""
    n = len(text)
    pos = _skip_classified(text, 0)
    while pos < n:
        buf: list[str] = []
        i = pos
        while i < n:
            ch = text[i]
            if ch == '"':
                j = i + 1
                while j < n:
                    c = text[j]
                    if c == '"':
                        if j + 1 < n and text[j + 1] == '"':
                            j += 2
                            continue
                        j += 1
                        break
                    j += 1
                buf.append(text[i:j])
                i = j
                continue
            if ch == "\n":
                i += 1
                break
            buf.append(ch)
            i += 1
        record = "".join(buf)
        pos = _skip_classified(text, i)
        if record.strip():
            yield record


def main() -> None:
    records: dict[str, dict] = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name):
        text = parse_file_text(path.read_bytes())
        for raw_record in logical_records(text):
            rec = parse_record(raw_record)
            records[rec["id"]] = rec
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for id_ in sorted(records):
            fh.write(json.dumps(records[id_], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
