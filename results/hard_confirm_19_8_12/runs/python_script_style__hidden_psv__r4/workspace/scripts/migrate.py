import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = "id | name | note | amount | tags"


def end_in_quotes(text):
    in_q = False
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if in_q:
            if c == '"':
                if i + 1 < n and text[i + 1] == '"':
                    i += 2
                    continue
                in_q = False
        else:
            if c == '"':
                in_q = True
        i += 1
    return in_q


def split_fields(text):
    fields = []
    buf = []
    in_q = False
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if in_q:
            if c == '"':
                if i + 1 < n and text[i + 1] == '"':
                    buf.append('""')
                    i += 2
                    continue
                in_q = False
            buf.append(c)
        else:
            if c == '"':
                in_q = True
                buf.append(c)
            elif c == '|':
                fields.append(''.join(buf))
                buf = []
            else:
                buf.append(c)
        i += 1
    fields.append(''.join(buf))
    return fields


def parse_field(raw):
    s = raw.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1].replace('""', '"')
    return s


def parse_amount(raw):
    s = raw.strip()
    neg = s.startswith('-')
    if neg:
        s = s[1:]
    if s.startswith('$'):
        s = s[1:]
    s = s.replace(',', '')
    m = re.fullmatch(r'(\d+)\.(\d{2})', s)
    if not m:
        raise ValueError(f"invalid amount: {raw!r}")
    cents = int(m.group(1)) * 100 + int(m.group(2))
    return -cents if neg else cents


def parse_tags(raw):
    out = set()
    for part in raw.split(','):
        t = part.strip()
        if t:
            out.add(t)
    return sorted(out)


def parse_records(text):
    lines = text.split('\n')
    records = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()
        if stripped == '' or stripped.startswith('#') or stripped == HEADER:
            i += 1
            continue
        acc = line
        i += 1
        while end_in_quotes(acc) and i < n:
            acc += '\n' + lines[i]
            i += 1
        fields = [parse_field(f) for f in split_fields(acc)]
        while len(fields) < 5:
            fields.append('')
        rid, name, note, amount, tags = fields[:5]
        records.append({
            "id": rid,
            "name": name,
            "note": note,
            "amount_cents": parse_amount(amount),
            "tags": parse_tags(tags),
        })
    return records


def main():
    data_dir = ROOT / "data"
    by_id = {}
    for path in sorted(data_dir.glob("batch_*.psv"), key=lambda p: p.name):
        text = path.read_text(encoding="utf-8")
        if text.startswith("\ufeff"):
            text = text[1:]
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        for rec in parse_records(text):
            by_id[rec["id"]] = rec
    out_dir = ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "records.jsonl"
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        for rid in sorted(by_id):
            f.write(json.dumps(by_id[rid], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
