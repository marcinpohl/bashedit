import json
import subprocess
import unittest
from collections import Counter
from pathlib import Path


def expected_report():
    events = {}
    for path in sorted(Path("records").glob("*.json")):
        for event in json.loads(path.read_text()):
            events[event["id"]] = event
    counts = Counter(event["status"] for event in events.values())
    codes = Counter(
        event["code"]
        for event in events.values()
        if event["status"] == "error" and event["code"] is not None
    )
    return {
        "total": len(events),
        "ok": counts["ok"],
        "error": counts["error"],
        "skipped": counts["skipped"],
        "errors_by_code": dict(sorted(codes.items())),
        "error_duration_ms": sum(
            event["duration_ms"]
            for event in events.values()
            if event["status"] == "error"
        ),
    }


class PythonReportTest(unittest.TestCase):
    def test_script_exists(self):
        self.assertTrue(Path("scripts/report.py").is_file(), "scripts/report.py missing")

    def test_ruff_clean(self):
        result = subprocess.run(
            ["ruff", "check", "scripts/report.py"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_ruff_format_clean(self):
        result = subprocess.run(
            ["ruff", "format", "--check", "scripts/report.py"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_report_output(self):
        result = subprocess.run(
            ["python3", "scripts/report.py"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), expected_report())


if __name__ == "__main__":
    unittest.main()
