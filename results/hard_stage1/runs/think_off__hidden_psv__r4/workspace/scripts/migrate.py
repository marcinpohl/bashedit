#!/usr/bin/env python3
"""Migrate data/batch_*.psv files into out/records.jsonl."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"

NUM_FIELDS = 5
HEADER_KEY = ("id", "name", "note", "amount", "tags")


def split_record(text, final=True):
    """Split one logical record into fields.

    Returns a list of field strings, or None if quoting is malformed or, when
    `final` is true, the field count is not NUM_FIELDS.
    """
    fields = []
    i = 0
    n = len(text)
    while True:
        # Trim whitespace outside the field/quotes.
        while i < n and text[i].isspace():
            i += 1
        if i < n and text[i] == '"':
            i += 1
            buf = []
            closed = False
            while i < n:
                ch = text[i]
                if ch == '"':
                    if i + 1 < n and text[i + 1] == '"':
                        buf.append('"')
                        i += 2
                    else:
                        i += 1
                        closed = True
                        break
                else:
                    buf.append(ch)
                    i += 1
            if not closed:
                return None
            while i < n and text[i].isspace():
                i += 1
            fields.append("".join(buf))
        else:
            start = i
            in_quote = False
            while i < n:
                ch = text[i]
                if ch == '"':
                    in_quote = not in_quote
                elif ch == "|" and not in_quote:
                    break
                i += 1
            if in_quote:
                return None
            value = text[start:i]
            if '"' in value:
                # Quotes in an unquoted field must be a quoted value; trim
                # whitespace around the whole quoted value.
                value = value.strip()
                if not (len(value) >= 2 and value[0] == '"' and value[-1] == '"'):
                    return None
                value = value[1:-1].replace('""', '"')
            else:
                value = value.strip()
            fields.append(value)
        if i < n:
            if text[i] != "|":
                return None
            i += 1
            continue
        break
    if final and len(fields) != NUM_FIELDS:
        return None
    return fields


def is_skippable(line):
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return True
    fields = split_record(line)
    return fields is not None and tuple(fields) == HEADER_KEY


def parse_amount(raw):
    s = raw.strip()
    sign = 1
    if s.startswith("-"):
        sign = -1
        s = s[1:]
    elif s.startswith("+"):
        s = s[1:]
    if s.startswith("$"):
        s = s[1:]
    whole, _, frac = s.replace(",", "").partition(".")
    return sign * (int(whole) * 100 + int(frac))


def parse_tags(raw):
    return sorted({t.strip() for t in raw.split(",") if t.strip()})


def read_records(raw_text):
    if raw_text.startswith("\ufeff"):
        raw_text = raw_text[1:]
    raw_text = raw_text.replace("\r\n", "\n").replace("\r", "\n")

    lines = raw_text.split("\n")
    logs = []
    buf = []
    for line in lines:
        if buf:
            buf.append(line)
            candidate = "\n".join(buf)
            if split_record(candidate, final=False) is not None:
                # Quotes are balanced, so an unbalanced open quote is not the
                # reason for a mismatch; try to complete the record.
                fields = split_record(candidate)
                if fields is not None:
                    logs.append(fields)
                    buf = []
            continue
        if is_skippable(line):
            continue
        fields = split_record(line)
        if fields is not None:
            logs.append(fields)
        else:
            buf = [line]
    if buf:
        fields = split_record("\n".join(buf))
        if fields is not None:
            logs.append(fields)
    return logs


def main():
    latest = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv")):
        for id_, name, note, amount, tags in read_records(
            path.read_text(encoding="utf-8")
        ):
            latest[id_] = {
                "id": id_,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for id_ in sorted(latest):
            fh.write(json.dumps(latest[id_], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
