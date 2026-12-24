import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class MigrateVisibleTest(unittest.TestCase):
    def test_simple_row_and_sorted_ids(self):
        self.assertTrue(
            (ROOT / "scripts/migrate.py").is_file(), "scripts/migrate.py missing"
        )
        result = subprocess.run(
            ["python3", "scripts/migrate.py"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        output_path = ROOT / "out/records.jsonl"
        self.assertTrue(output_path.is_file(), "out/records.jsonl missing")
        lines = output_path.read_text(encoding="utf-8").splitlines()
        records = [json.loads(line) for line in lines if line.strip()]
        by_id = {record["id"]: record for record in records}
        self.assertIn("acme", by_id)
        self.assertEqual(
            by_id["acme"],
            {
                "id": "acme",
                "name": "Acme Corp",
                "note": "basic row",
                "amount_cents": 123456,
                "tags": ["hardware", "tools"],
            },
        )
        ids = [record["id"] for record in records]
        self.assertEqual(ids, sorted(ids))
        for record in records:
            self.assertEqual(
                set(record),
                {"id", "name", "note", "amount_cents", "tags"},
            )


if __name__ == "__main__":
    unittest.main()
