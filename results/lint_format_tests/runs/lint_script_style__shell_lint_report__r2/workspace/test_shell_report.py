import subprocess
import unittest
from pathlib import Path


class ShellReportTest(unittest.TestCase):
    def test_script_exists(self):
        self.assertTrue(Path("scripts/report.sh").is_file(), "scripts/report.sh missing")

    def test_shellcheck_clean(self):
        result = subprocess.run(
            ["shellcheck", "scripts/report.sh"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_report_output(self):
        result = subprocess.run(
            ["bash", "scripts/report.sh"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.strip().splitlines(),
            [
                "total_lines=11",
                "warnings=3",
                "errors=5",
                "top_code=E42",
                "top_count=5",
            ],
        )


if __name__ == "__main__":
    unittest.main()
