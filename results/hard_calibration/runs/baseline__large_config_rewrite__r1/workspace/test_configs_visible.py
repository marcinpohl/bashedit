import json
import unittest
from pathlib import Path


class MigratedConfigVisibleTests(unittest.TestCase):
    def test_all_configs_exist(self):
        files = sorted(Path("configs").rglob("*.json"))
        self.assertEqual(len(files), 40)

    def test_alpha_service_01_is_migrated(self):
        path = Path("configs/alpha/service_01.json")
        self.assertTrue(path.is_file())
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["schema_version"], 2)
        self.assertEqual(data["port"], 8001)
        self.assertIs(data["enabled"], True)
        self.assertNotIn("legacy_port", data)
        self.assertNotIn("deprecated", data)
        self.assertEqual(data["service"], "svc-alpha-01")
        self.assertEqual(data["retries"], 1)
        self.assertEqual(data["routing"]["legacy_port"], 9001)
        self.assertEqual(data["routing"]["enabled"], "yes")
        self.assertIn("deprecated", data["routing"])
        fallback = data["routing"]["fallback_endpoints"][0]
        self.assertEqual(fallback["legacy_port"], 7001)
        self.assertEqual(fallback["enabled"], "no")
        self.assertIs(fallback["deprecated"], True)
