import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class ReportVisibleTest(unittest.TestCase):
    def test_report_shape_and_ok_count(self):
        self.assertTrue(
            (ROOT / "scripts/report.py").is_file(), "scripts/report.py missing"
        )
        result = subprocess.run(
            ["python3", "scripts/report.py"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertIsInstance(report, dict)
        for key in (
            "total",
            "ok",
            "error",
            "skipped",
            "errors_by_code",
            "error_duration_ms",
        ):
            self.assertIn(key, report)
        self.assertEqual(report["total"], 7)
        self.assertEqual(report["ok"], 2)


if __name__ == "__main__":
    unittest.main()
