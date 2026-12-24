import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_PATH = ROOT / "out" / "records.jsonl"
HEADER_FIELDS = ["id", "name", "note", "amount", "tags"]


def is_header(line):
    parts = [part.strip() for part in line.split("|")]
    return parts == HEADER_FIELDS


def scan_quote_state(line, quote_open):
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if quote_open:
            if ch == '"':
                if i + 1 < n and line[i + 1] == '"':
                    i += 2
                    continue
                quote_open = False
            i += 1
        else:
            if ch == '"':
                quote_open = True
            i += 1
    return quote_open


def split_fields(line):
    fields = []
    current = []
    state = "start"  # start, unquoted, quoted, after
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if state == "start":
            if ch == "|":
                fields.append("")
                i += 1
            elif ch.isspace():
                i += 1
            elif ch == '"':
                state = "quoted"
                i += 1
            else:
                current.append(ch)
                state = "unquoted"
                i += 1
        elif state == "unquoted":
            if ch == "|":
                fields.append("".join(current).strip())
                current = []
                state = "start"
                i += 1
            else:
                current.append(ch)
                i += 1
        elif state == "quoted":
            if ch == '"':
                if i + 1 < n and line[i + 1] == '"':
                    current.append('"')
                    i += 2
                else:
                    state = "after"
                    i += 1
            else:
                current.append(ch)
                i += 1
        else:  # after closing quote
            if ch == "|":
                fields.append("".join(current))
                current = []
                state = "start"
                i += 1
            else:
                # whitespace outside quotes is ignored
                i += 1
    fields.append("".join(current) if state != "start" else "")
    # For a quoted field that was just closed, current holds its value.
    # Adjust case where trailing whitespace after quote left state == "after":
    if state == "after":
        fields[-1] = "".join(current)
    return fields


def parse_amount(text):
    s = text.strip()
    negative = False
    if s.startswith("-"):
        negative = True
        s = s[1:]
    if s.startswith("$"):
        s = s[1:]
    s = s.replace(",", "")
    whole, frac = s.split(".")
    cents = int(whole) * 100 + int(frac)
    return -cents if negative else cents


def parse_tags(text):
    if not text.strip():
        return []
    tags = [tag.strip() for tag in text.split(",")]
    return sorted({tag for tag in tags if tag})


def parse_record(line):
    fields = split_fields(line)
    while len(fields) < 5:
        fields.append("")
    id_, name, note, amount, tags = fields[:5]
    return {
        "id": id_,
        "name": name,
        "note": note,
        "amount_cents": parse_amount(amount),
        "tags": parse_tags(tags),
    }


def parse_file(path, records):
    text = path.read_text(encoding="utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    buffer = []
    in_quote = False
    for line in text.split("\n"):
        if not in_quote:
            if not line.strip():
                continue
            if line.lstrip().startswith("#"):
                continue
            if is_header(line):
                continue
        buffer.append(line)
        in_quote = scan_quote_state(line, in_quote)
        if not in_quote:
            record_line = "\n".join(buffer)
            buffer = []
            record = parse_record(record_line)
            records[record["id"]] = record
    if buffer:
        record = parse_record("\n".join(buffer))
        records[record["id"]] = record


def main():
    records = {}
    files = sorted(DATA_DIR.glob("batch_*.psv"), key=lambda p: p.name)
    for path in files:
        parse_file(path, records)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for record_id in sorted(records):
            f.write(json.dumps(records[record_id], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
