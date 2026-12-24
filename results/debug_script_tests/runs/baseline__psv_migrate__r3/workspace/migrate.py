import csv
import json
from decimal import Decimal
from pathlib import Path


def parse_files():
    by_id = {}
    for path in sorted(Path("data").glob("batch_*.psv")):
        for line in path.read_text().splitlines():
            text = line.strip()
            if not text or text.startswith("#"):
                continue
            if text.replace(" ", "").lower() == "id|name|note|amount|tags":
                continue
            fields = next(
                csv.reader([line], delimiter="|", quotechar='"', skipinitialspace=True)
            )
            if len(fields) != 5:
                raise ValueError(f"bad line in {path}: {line!r}")
            rec_id, name, note, amount, tags = (field.strip() for field in fields)
            cents = int(
                (Decimal(amount.replace("$", "").replace(",", "")) * 100)
                .to_integral_exact()
            )
            tag_list = sorted({tag.strip() for tag in tags.split(",") if tag.strip()})
            by_id[int(rec_id)] = {
                "id": int(rec_id),
                "name": name,
                "note": note,
                "amount_cents": cents,
                "tags": tag_list,
            }
    return by_id


def main():
    out = Path("out/records.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    by_id = parse_files()
    lines = [json.dumps(by_id[key], ensure_ascii=False) for key in sorted(by_id)]
    out.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
