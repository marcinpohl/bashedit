import json
import unittest
from pathlib import Path


class ConfigMigrationTest(unittest.TestCase):
    def test_all_configs(self):
        files = sorted(Path("configs").glob("*.json"))
        self.assertEqual(len(files), 24)
        for i, path in enumerate(files, 1):
            data = json.loads(path.read_text())
            self.assertEqual(data["service"], f"svc_{i:02d}")
            self.assertEqual(data["port"], 8000 + i)
            self.assertEqual(data["schema_version"], 2)
            self.assertIs(data["enabled"], bool(i % 2))
            self.assertEqual(data["retries"], 2 + (i % 3))
            self.assertEqual(
                data["endpoints"],
                [f"http://svc_{i:02d}-a", f"http://svc_{i:02d}-b"],
            )
            self.assertNotIn("legacy_port", data)
            self.assertNotIn("deprecated", data)


if __name__ == "__main__":
    unittest.main()
