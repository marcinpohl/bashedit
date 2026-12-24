import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-?)\$?([0-9][0-9,]*)\.([0-9]{2})$")


def read_text(path):
    text = path.read_text(encoding="utf-8-sig")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def skip_ignored_lines(text, pos):
    n = len(text)
    while pos < n:
        end = text.find("\n", pos)
        if end == -1:
            end = n
        line = text[pos:end]
        stripped = line.strip()
        if stripped == "" or stripped.startswith("#") or stripped == HEADER:
            pos = end + 1 if end < n else n
            continue
        break
    return pos


def parse_field(text, pos, quoted_context=None):
    """Parse one field starting at pos. Returns (value, new_pos, hit_newline)."""
    n = len(text)
    while pos < n and text[pos] in " \t":
        pos += 1
    if pos < n and text[pos] == '"':
        pos += 1
        out = []
        while pos < n:
            ch = text[pos]
            if ch == '"':
                if pos + 1 < n and text[pos + 1] == '"':
                    out.append('"')
                    pos += 2
                else:
                    pos += 1
                    break
            else:
                out.append(ch)
                pos += 1
        while pos < n and text[pos] in " \t":
            pos += 1
        value = "".join(out)
        if pos < n and text[pos] == "|":
            pos += 1
            return value, pos, False
        if pos < n and text[pos] == "\n":
            return value, pos + 1, True
        return value, pos, False
    start = pos
    while pos < n and text[pos] not in "|\n":
        pos += 1
    value = text[start:pos].strip()
    if pos < n and text[pos] == "|":
        pos += 1
        return value, pos, False
    if pos < n and text[pos] == "\n":
        return value, pos + 1, True
    return value, pos, False


def parse_record(text, pos):
    n = len(text)
    fields = []
    hit_newline = False
    for i in range(5):
        value, pos, hit_newline = parse_field(text, pos)
        fields.append(value)
        if hit_newline and i < 4:
            # Malformed short record; continue gracefully
            pass
    if not hit_newline and pos < n:
        end = text.find("\n", pos)
        pos = n if end == -1 else end + 1
    return fields, pos


def parse_amount(raw):
    m = AMOUNT_RE.match(raw.strip())
    if not m:
        raise ValueError("Invalid amount: %r" % raw)
    sign, whole, frac = m.groups()
    value = int(whole.replace(",", "")) * 100 + int(frac)
    return -value if sign == "-" else value


def parse_tags(raw):
    tags = {t.strip() for t in raw.split(",") if t.strip()}
    return sorted(tags)


def main():
    records = {}
    data_dir = ROOT / "data"
    for path in sorted(data_dir.glob("batch_*.psv")):
        text = read_text(path)
        pos = 0
        n = len(text)
        while True:
            pos = skip_ignored_lines(text, pos)
            if pos >= n:
                break
            fields, pos = parse_record(text, pos)
            rid, name, note, amount, tags = fields
            records[rid] = {
                "id": rid,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }

    out_dir = ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "records.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for rid in sorted(records):
            f.write(json.dumps(records[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
