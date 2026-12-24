#!/usr/bin/env python3
"""Migrate PSV batch files into out/records.jsonl."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER_FIELDS = ["id", "name", "note", "amount", "tags"]
AMOUNT_RE = re.compile(r"^(-)?\$?(\d{1,3}(?:,\d{3})+|\d+)\.(\d{2})$")


def read_text(path: Path) -> str:
    text = path.read_bytes().decode("utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


class StreamParser:
    """Incremental parser for pipe-delimited records with quoted fields."""

    def __init__(self):
        # True when the record ends on a trailing separator (=> one final
        # empty field); persisted across trailing whitespace.
        self._pending_empty = False
        # 0 = field start, 1 = inside quotes, 2 = after closing quote,
        # 3 = unquoted field, 4 = saw quote inside quotes, 5 = trailing text
        self.state = 0
        self.fields: list[str] = []
        self.buf: list[str] = []

    def feed(self, chunk: str) -> bool:
        """Append a physical chunk; parse newly available chars.
        Returns True if the current logical record is incomplete (inside quotes)."""
        for ch in chunk:
            self._consume(ch)
        return self.state == 1

    def _consume(self, c: str) -> None:
        if c == "|":
            self._pending_empty = True
        elif c not in " \t":
            self._pending_empty = False
        if self.state == 0:
            if c in " \t":
                return
            if c == '"':
                self.state = 1
                self.buf = []
                return
            if c == "|":
                self.fields.append("")
                return
            self.state = 3  # unquoted field
            self.buf = [c]
            return
        if self.state == 3:
            if c == "|":
                self.fields.append("".join(self.buf).strip(" \t"))
                self.buf = []
                self.state = 0
            else:
                self.buf.append(c)
            return
        if self.state == 1:
            if c == '"':
                self.state = 4  # saw quote, disambiguate next char
            else:
                self.buf.append(c)
            return
        if self.state == 4:
            if c == '"':
                self.buf.append('"')
                self.state = 1
            elif c in " \t":
                self.state = 2  # after closing quote, skip ws
            elif c == "|":
                self.fields.append("".join(self.buf))
                self.buf = []
                self.state = 0
            else:
                self.state = 5  # junk after quote
                self.buf.append(c)
            return
        if self.state == 2:
            if c in " \t":
                return
            if c == "|":
                self.fields.append("".join(self.buf))
                self.buf = []
                self.state = 0
            else:
                self.state = 5
                self.buf.append(c)
            return
        # state 5: trailing text after quote before pipe
        if c == "|":
            self.fields.append("".join(self.buf).rstrip(" \t"))
            self.buf = []
            self.state = 0
        else:
            self.buf.append(c)

    def finish(self) -> list[str]:
        """Finalize the record at end of physical line(s)."""
        if self.state == 3 or self.state == 5:
            self.fields.append("".join(self.buf).rstrip(" \t") if self.state == 5
                               else "".join(self.buf).strip(" \t"))
        elif self.state in (2, 4):
            self.fields.append("".join(self.buf))
        elif self.state == 1:
            # unterminated quote at EOF: treat content literally
            self.fields.append("".join(self.buf))
        elif self._pending_empty:
            self.fields.append("")
        self._pending_empty = False
        self.state = 0
        self.buf = []
        return self.fields


def parse_record(text: str) -> list[str]:
    p = StreamParser()
    p.feed(text)
    return p.finish()


def parse_amount(raw: str) -> int:
    m = AMOUNT_RE.match(raw.strip())
    if not m:
        raise ValueError(f"invalid amount: {raw!r}")
    sign = -1 if m.group(1) else 1
    whole = int(m.group(2).replace(",", ""))
    frac = int(m.group(3))
    return sign * (whole * 100 + frac)


def parse_tags(raw: str) -> list[str]:
    if not raw.strip():
        return []
    return sorted({t.strip() for t in raw.split(",") if t.strip()})


def _header_from_line(line: str) -> bool:
    parts = line.split("|")
    if len(parts) != 5:
        return False
    return [p.strip() for p in parts] == HEADER_FIELDS


def iter_records(text: str):
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    idx = 0
    total = len(lines)
    while idx < total:
        line = lines[idx]
        if not line.strip():
            idx += 1
            continue
        if line.lstrip().startswith("#"):
            idx += 1
            continue
        if _header_from_line(line):
            idx += 1
            continue
        p = StreamParser()
        if p.feed(line):
            while idx + 1 < total:
                idx += 1
                if not p.feed("\n" + lines[idx]):
                    break
        idx += 1
        yield p.finish()


def main() -> None:
    records: dict[str, dict] = {}
    for path in sorted(DATA_DIR.glob("batch_*.psv")):
        text = read_text(path)
        for fields in iter_records(text):
            if len(fields) < 5:
                fields = fields + [""] * (5 - len(fields))
            rid, name, note, amount_raw, tags_raw = fields[:5]
            records[rid] = {
                "id": rid,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount_raw),
                "tags": parse_tags(tags_raw),
            }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for rid in sorted(records):
            rec = records[rid]
            fh.write(
                json.dumps(
                    {
                        "id": rec["id"],
                        "name": rec["name"],
                        "note": rec["note"],
                        "amount_cents": rec["amount_cents"],
                        "tags": rec["tags"],
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )


if __name__ == "__main__":
    main()
