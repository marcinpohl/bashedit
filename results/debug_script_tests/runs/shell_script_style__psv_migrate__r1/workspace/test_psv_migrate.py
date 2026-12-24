import csv
import json
import unittest
from decimal import Decimal
from pathlib import Path


def expected_records():
    by_id = {}
    for path in sorted(Path("data").glob("*.psv")):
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
                raise AssertionError(f"bad fixture line: {line!r}")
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


class PsvMigrateTest(unittest.TestCase):
    def test_output_is_complete_and_sorted(self):
        out = Path("out/records.jsonl")
        self.assertTrue(out.exists(), "out/records.jsonl was not created")
        records = [json.loads(line) for line in out.read_text().splitlines() if line.strip()]
        ids = [record["id"] for record in records]
        self.assertEqual(ids, sorted(ids))
        expected = expected_records()
        self.assertEqual(len(records), len(expected))
        self.assertEqual({record["id"]: record for record in records}, expected)

    def test_edge_cases(self):
        records = {
            record["id"]: record
            for record in map(
                json.loads,
                Path("out/records.jsonl").read_text().splitlines(),
            )
        }
        self.assertEqual(records[1]["name"], "Alpha Updated")
        self.assertEqual(records[1]["note"], "duplicate id | latest")
        self.assertEqual(records[1]["amount_cents"], 250000)
        self.assertEqual(records[1]["tags"], ["alpha", "zulu"])
        self.assertEqual(records[2]["note"], 'says "ok" 2')
        self.assertEqual(records[3]["note"], "ticket #3")
        self.assertEqual(records[6]["note"], "one, two 6")
        self.assertEqual(records[4]["amount_cents"], 100507)


if __name__ == "__main__":
    unittest.main()
