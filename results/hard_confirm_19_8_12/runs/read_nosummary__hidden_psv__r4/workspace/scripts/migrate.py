import json
import re
from pathlib import Path

HEADER = "id | name | note | amount | tags"
AMOUNT_RE = re.compile(r"^(-)?\$?([0-9][0-9,]*)(\.[0-9]{2})$")


def finish_field(buf, quoted):
    if quoted:
        return "".join(buf)
    return "".join(buf).strip()


def parse_record(text, i):
    fields = []
    buf = []
    quoted = False
    closed = False
    in_quote = False
    n = len(text)

    while i < n:
        c = text[i]
        if in_quote:
            if c == '"':
                if i + 1 < n and text[i + 1] == '"':
                    buf.append('"')
                    i += 2
                    continue
                in_quote = False
                closed = True
                i += 1
                continue
            buf.append(c)
            i += 1
            continue

        if c == '"' and not quoted:
            # Discard leading whitespace outside the opening quote.
            if "".join(buf).strip() == "":
                buf = []
            else:
                buf = ["".join(buf).lstrip()]
            quoted = True
            in_quote = True
            i += 1
            continue

        if quoted and closed:
            # Trim whitespace outside the closing quote.
            if c.isspace() and c != "\n":
                i += 1
                continue
            if c == "|":
                fields.append(finish_field(buf, quoted))
                buf = []
                quoted = closed = False
                i += 1
                continue
            if c == "\n":
                fields.append(finish_field(buf, quoted))
                return fields, i + 1
            buf.append(c)
            i += 1
            continue

        if c == "|":
            fields.append(finish_field(buf, quoted))
            buf = []
            quoted = closed = False
            i += 1
            continue
        if c == "\n":
            fields.append(finish_field(buf, quoted))
            return fields, i + 1
        buf.append(c)
        i += 1

    fields.append(finish_field(buf, quoted))
    return fields, i


def parse_amount(value):
    value = value.strip()
    match = AMOUNT_RE.match(value)
    if not match:
        raise ValueError(f"invalid amount: {value!r}")
    negative, whole, frac = match.groups()
    whole = whole.replace(",", "")
    cents = int(whole) * 100 + int(frac[1:])
    if negative:
        cents = -cents
    return cents


def parse_tags(value):
    if not value.strip():
        return []
    tags = {tag.strip() for tag in value.split(",")}
    tags.discard("")
    return sorted(tags)


def parse_file(path):
    text = path.read_text(encoding="utf-8-sig")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    records = []
    i = 0
    n = len(text)
    while i < n:
        line_end = text.find("\n", i)
        if line_end == -1:
            line_end = n
        line = text[i:line_end]
        stripped = line.strip()
        if stripped == "" or stripped.startswith("#") or stripped == HEADER:
            i = line_end + 1 if line_end < n else n
            continue
        fields, i = parse_record(text, i)
        while len(fields) < 5:
            fields.append("")
        rec_id, name, note, amount, tags = fields[:5]
        records.append(
            {
                "id": rec_id,
                "name": name,
                "note": note,
                "amount_cents": parse_amount(amount),
                "tags": parse_tags(tags),
            }
        )
    return records


def main():
    root = Path(__file__).resolve().parent.parent
    data_dir = root / "data"
    out_dir = root / "out"
    out_dir.mkdir(parents=True, exist_ok=True)

    by_id = {}
    for path in sorted(data_dir.glob("batch_*.psv"), key=lambda p: p.name):
        for record in parse_file(path):
            by_id[record["id"]] = record

    output_path = out_dir / "records.jsonl"
    with output_path.open("w", encoding="utf-8", newline="\n") as fh:
        for rec_id in sorted(by_id):
            rec = by_id[rec_id]
            obj = {
                "id": rec["id"],
                "name": rec["name"],
                "note": rec["note"],
                "amount_cents": rec["amount_cents"],
                "tags": rec["tags"],
            }
            fh.write(json.dumps(obj, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
