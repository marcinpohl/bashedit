import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class SummaryVisibleTest(unittest.TestCase):
    def test_script_output(self):
        self.assertTrue(
            (ROOT / "scripts/summarize.sh").is_file(),
            "scripts/summarize.sh missing",
        )
        result = subprocess.run(
            ["bash", "scripts/summarize.sh"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.strip().splitlines(),
            [
                "total_lines=9",
                "warnings=2",
                "errors=4",
                "top_code=E42",
                "top_count=4",
            ],
        )


if __name__ == "__main__":
    unittest.main()
