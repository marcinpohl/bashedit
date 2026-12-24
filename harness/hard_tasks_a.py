"""Hard-task fixtures and verifiers for the PSV and repair scenarios."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

try:  # Loaded with harness/ on sys.path by the experiment runner.
    from hard_common import lint_gate, protected_ok, run, snapshot_hashes, write_files
except ImportError:  # Loaded as part of the harness package.
    from harness.hard_common import lint_gate, protected_ok, run, snapshot_hashes, write_files


# ---------------------------------------------------------------------------
# 1. hidden_psv
# ---------------------------------------------------------------------------

_PSV_HEADER = "id | name | note | amount | tags"

_PSV_DATA: dict[str, str] = {
    "data/batch_01.psv": (
        "# first batch\n"
        "id | name | note | amount | tags\n"
        "\n"
        "acme | Acme Corp | basic row | 1234.56 | tools, hardware\n"
        '"beta" | "Beta | Labs" | "Has ""quotes"" inside" | -$50.00 | b, a, b\n'
        "  gamma  |  Gamma LLC  |   spaced note   | $1,200.00 | zeta, alpha, zeta\n"
        'hotel | Hotel | "note, with comma" | 10.00 | a,b\n'
        "dup | First Dup | first version | 1.00 | one\n"
        "delta | Delta |  | 0.00 | \n"
    ),
    "data/batch_02.psv": (
        "# second batch\n"
        "id | name | note | amount | tags\n"
        "\n"
        'echo | Echo | "Line with | pipe" | 99.90 | c\n'
        "dup | Second Dup | final version | 2.50 | two, two\n"
        "foxtrot | Foxtrot |   | -0.05 | x\n"
        'golf | Golf | "semi;colon, comma" | -1,000.00 | q, p, q, p\n'
        'lima | Lima | "first line | with pipe\n'
        'second line ""quoted""\n'
        'third line" | 3.50 | m, n\n'
    ),
    "data/batch_03.psv": (
        "\ufeff# third batch\r\n"
        "id | name | note | amount | tags\r\n"
        "\r\n"
        '"#india" | "  Padded Name  " | "  padded note  " | 12.34 | a, b\r\n'
        'juliet | "  Juliet  " | "" | $0.25 | \r\n'
        'kilo | Kilo | "# hash note" | 7.00 | c, c\r\n'
    ),
}

_PSV_TEST = '''import json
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
'''


def _files_psv() -> dict[str, str]:
    files = dict(_PSV_DATA)
    files["test_psv_visible.py"] = _PSV_TEST
    return files


def _unquote_psv_field(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        value = value[1:-1].replace('""', '"')
    return value


def _split_psv_records(text: str) -> list[str]:
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    records: list[str] = []
    buf_lines: list[str] = []
    in_quotes = False
    for line in text.split("\n"):
        if not in_quotes and not buf_lines:
            stripped = line.strip()
            if (
                not stripped
                or stripped.startswith("#")
                or stripped == _PSV_HEADER
            ):
                continue
        buf_lines.append(line)
        i = 0
        while i < len(line):
            ch = line[i]
            if in_quotes:
                if ch == '"':
                    if i + 1 < len(line) and line[i + 1] == '"':
                        i += 2
                        continue
                    in_quotes = False
            elif ch == '"':
                in_quotes = True
            i += 1
        if not in_quotes:
            records.append("\n".join(buf_lines))
            buf_lines = []
    if buf_lines:
        records.append("\n".join(buf_lines))
    return records


def _parse_psv_line(raw: str) -> list[str]:
    fields: list[str] = []
    buf: list[str] = []
    in_quotes = False
    i = 0
    while i < len(raw):
        ch = raw[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < len(raw) and raw[i + 1] == '"':
                    buf.append('""')
                    i += 2
                    continue
                in_quotes = False
                buf.append(ch)
                i += 1
                continue
            buf.append(ch)
            i += 1
            continue
        if ch == '"':
            in_quotes = True
            buf.append(ch)
            i += 1
            continue
        if ch == "|":
            fields.append("".join(buf))
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    fields.append("".join(buf))
    return [_unquote_psv_field(field) for field in fields]


def _parse_amount_cents(raw: str) -> int:
    value = raw.strip()
    sign = 1
    if value.startswith("-"):
        sign = -1
        value = value[1:]
    if value.startswith("$"):
        value = value[1:]
    value = value.replace(",", "")
    whole, dot, frac = value.partition(".")
    if not dot or len(frac) != 2 or not whole.isdigit() or not frac.isdigit():
        raise ValueError(f"invalid amount: {raw!r}")
    return sign * (int(whole) * 100 + int(frac))


def _expected_psv_records() -> list[dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    for rel in sorted(_PSV_DATA):
        for raw in _split_psv_records(_PSV_DATA[rel]):
            fields = _parse_psv_line(raw)
            if len(fields) != 5:
                raise ValueError(f"bad fixture record: {raw!r}")
            rec_id, name, note, amount_raw, tags_raw = fields
            tags = sorted(
                {tag.strip() for tag in tags_raw.split(",") if tag.strip()}
            )
            records[rec_id] = {
                "id": rec_id,
                "name": name,
                "note": note,
                "amount_cents": _parse_amount_cents(amount_raw),
                "tags": tags,
            }
    return [records[rec_id] for rec_id in sorted(records)]


def _verify_psv(
    root: Path, protected: dict[str, str], config_id: str | None
) -> dict[str, Any]:
    checks: dict[str, Any] = {}
    checks["protected_unchanged"] = protected_ok(root, protected)
    script = root / "scripts/migrate.py"
    checks["script_exists"] = script.is_file()

    rc, out = run(["python3", "-m", "unittest", "-q"], root)
    checks["tests_ok"] = rc == 0
    checks["tests_output"] = out[-2000:]

    expected = _expected_psv_records()
    output_path = root / "out/records.jsonl"
    if output_path.is_file():
        output_path.unlink()
    run_rc, run_out = run(["python3", "scripts/migrate.py"], root)
    checks["script_run_ok"] = run_rc == 0
    checks["script_output"] = run_out[-2000:]

    actual: list[Any] | None = None
    parse_error = ""
    if output_path.is_file():
        try:
            raw_output = output_path.read_text(encoding="utf-8")
            actual = [
                json.loads(line) for line in raw_output.splitlines() if line.strip()
            ]
        except (OSError, ValueError) as exc:
            parse_error = str(exc)
    else:
        parse_error = "out/records.jsonl was not created"

    output_ok = actual == expected
    checks["output_matches_expected"] = output_ok
    checks["expected_record_count"] = len(expected)
    checks["expected_jsonl"] = "\n".join(
        json.dumps(record, sort_keys=True) for record in expected
    )
    if actual is not None:
        checks["actual_jsonl"] = "\n".join(
            json.dumps(record, sort_keys=True) for record in actual
        )
    if parse_error:
        checks["output_parse_error"] = parse_error

    lint = lint_gate(root, config_id, required_py=["scripts/migrate.py"])
    checks["lint_gated"] = lint["lint_gated"]
    checks["lint_ok"] = lint["lint_ok"]
    checks["lint_checks"] = lint["lint_checks"]

    success = bool(
        checks["protected_unchanged"]
        and checks["script_exists"]
        and checks["tests_ok"]
        and checks["script_run_ok"]
        and output_ok
        and lint["lint_ok"]
    )
    return {"success": success, "checks": checks}


# ---------------------------------------------------------------------------
# 2. broken_py_repair
# ---------------------------------------------------------------------------

_PY_BATCHES: list[list[dict[str, Any]]] = [
    [
        {
            "id": "a1",
            "status": "ok",
            "code": None,
            "duration_ms": 100,
            "tags": ["x"],
        },
        {
            "id": "a2",
            "status": "error",
            "code": "E_BAD",
            "duration_ms": 50,
            "tags": [],
        },
        {
            "id": "dup",
            "status": "error",
            "code": "E_FIRST",
            "duration_ms": 999,
            "tags": ["old"],
        },
        {
            "id": "a3",
            "status": "skipped",
            "code": "NOPE",
            "duration_ms": 0,
            "tags": [],
        },
    ],
    [
        {
            "id": "a4",
            "status": "error",
            "code": None,
            "duration_ms": -10,
            "tags": ["neg"],
        },
        {
            "id": "dup",
            "status": "ok",
            "code": "E_IGNORED",
            "duration_ms": 5,
            "tags": ["new"],
        },
        {
            "id": "a2",
            "status": "error",
            "code": "E_BAD",
            "duration_ms": 25,
            "tags": [],
        },
        {
            "id": "a5",
            "status": "skipped",
            "code": None,
            "duration_ms": 7,
            "tags": [],
        },
        {
            "id": "a6",
            "status": "error",
            "code": "E_WORSE",
            "duration_ms": 0,
            "tags": [],
        },
        {
            "id": " A2 ",
            "status": "error",
            "code": "E_CASE",
            "duration_ms": 33,
            "tags": ["ws"],
        },
        {
            "id": "  DuP  ",
            "status": "ok",
            "code": "E_IGNORED2",
            "duration_ms": 8,
            "tags": [],
        },
    ],
]

_PY_REPORT_BUGGY = '''import os
import sys
import json


def main():
    events = {}
    for filename in sorted(os.listdir("records")):
        if not filename.endswith(".json"):
            continue
        with open(os.path.join("records", filename), encoding="utf-8") as handle:
            batch = json.load(handle)
        for event in batch:
            if event["id"] not in events:
                events[event["id"]] = event

    total = len(events)
    ok = sum(1 for event in events.values() if event["status"] == "ok")
    error = sum(1 for event in events.values() if event["status"] == "error")
    skipped = sum(1 for event in events.values() if event["status"] == "skipped")
    errors_by_code = {}
    error_duration_ms = 0
    for event in events.values():
        errors_by_code[event["code"]] = errors_by_code.get(event["code"], 0) + 1
        if event["status"] == "error" and event["code"] is not None:
            error_duration_ms += event["duration_ms"]
    report = {'total': total, 'ok': ok, 'error': error, 'skipped': skipped, 'errors_by_code': errors_by_code, 'error_duration_ms': error_duration_ms}
    print(json.dumps(report))


if __name__ == "__main__":
    main()
'''

_PY_TEST = '''import json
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
'''


def _files_py() -> dict[str, str]:
    files: dict[str, str] = {
        "test_reports.py": _PY_TEST,
        "scripts/report.py": _PY_REPORT_BUGGY,
    }
    for index, batch in enumerate(_PY_BATCHES, start=1):
        files[f"records/batch_{index:02d}.json"] = (
            json.dumps(batch, indent=2) + "\n"
        )
    return files


def _expected_py_report() -> dict[str, Any]:
    unique: dict[str, dict[str, Any]] = {}
    for batch in _PY_BATCHES:
        for event in batch:
            key = event["id"].strip().casefold()
            stored = dict(event)
            stored["id"] = event["id"].strip()
            unique[key] = stored

    errors_by_code: dict[str, int] = {}
    error_duration_ms = 0
    for event in unique.values():
        if event["status"] != "error":
            continue
        error_duration_ms += event["duration_ms"]
        code = event["code"]
        if code is not None:
            errors_by_code[code] = errors_by_code.get(code, 0) + 1

    return {
        "total": len(unique),
        "ok": sum(1 for event in unique.values() if event["status"] == "ok"),
        "error": sum(1 for event in unique.values() if event["status"] == "error"),
        "skipped": sum(
            1 for event in unique.values() if event["status"] == "skipped"
        ),
        "errors_by_code": errors_by_code,
        "error_duration_ms": error_duration_ms,
    }


def _verify_py(
    root: Path, protected: dict[str, str], config_id: str | None
) -> dict[str, Any]:
    checks: dict[str, Any] = {}
    checks["protected_unchanged"] = protected_ok(root, protected)
    script = root / "scripts/report.py"
    checks["script_exists"] = script.is_file()

    rc, out = run(["python3", "-m", "unittest", "-q"], root)
    checks["tests_ok"] = rc == 0
    checks["tests_output"] = out[-2000:]

    expected = _expected_py_report()
    run_rc, run_out = run(["python3", "scripts/report.py"], root)
    checks["script_run_ok"] = run_rc == 0
    checks["script_output"] = run_out[-2000:]

    actual: Any = None
    parse_error = ""
    try:
        actual = json.loads(run_out)
    except ValueError as exc:
        parse_error = str(exc)
    if parse_error:
        checks["output_parse_error"] = parse_error

    output_ok = run_rc == 0 and actual == expected
    checks["output_matches_expected"] = output_ok
    checks["expected_report"] = json.dumps(expected, sort_keys=True)
    if actual is not None:
        checks["actual_report"] = json.dumps(actual, sort_keys=True)

    lint = lint_gate(root, config_id, required_py=["scripts/report.py"])
    checks["lint_gated"] = lint["lint_gated"]
    checks["lint_ok"] = lint["lint_ok"]
    checks["lint_checks"] = lint["lint_checks"]

    success = bool(
        checks["protected_unchanged"]
        and checks["script_exists"]
        and checks["tests_ok"]
        and checks["script_run_ok"]
        and output_ok
        and lint["lint_ok"]
    )
    return {"success": success, "checks": checks}


# ---------------------------------------------------------------------------
# 3. broken_sh_repair
# ---------------------------------------------------------------------------

_SH_DATA: dict[str, str] = {
    "data/service.log": (
        '2026-01-01T00:01:00 INFO E42 "startup complete"\n'
        '2026-01-01T00:02:00 WARN W17 "disk usage 91%"\n'
        '2026-01-01T00:03:00 ERROR E42 "request failed: timeout"\n'
        '2026-01-01T00:04:00 ERROR E09 "cannot open file"\n'
        "   \n"
    ),
    "data/service one.log": (
        '2026-01-01T00:05:00 WARN W17 "retry scheduled"\n'
        '2026-01-01T00:06:00 ERROR E42 "request failed again"\n'
        "\n"
        '2026-01-01T00:07:00 INFO E42 "recovered after retry"\n'
    ),
    "data/comments.log": (
        '2026-01-01T00:08:00 ERROR W17 "failed # not a comment"\n'
        '2026-01-01T00:09:00 INFO B07 "health check"\n'
    ),
}

_SH_EXTRA_LOG = (
    '2026-01-02T00:01:00 WARN Z99 "extra warning"\n'
    '2026-01-02T00:02:00 ERROR Z99 "extra error one"\n'
    '2026-01-02T00:03:00 ERROR Z99 "extra error two"\n'
    '2026-01-02T00:04:00 INFO Z99 "extra info"\n'
)

_SH_SCRIPT_BUGGY = '''#!/usr/bin/env bash
set -u

total=0
warnings=0
errors=0
top_code=""
top_count=0

for f in $(ls data/*.log); do
  while read -r line; do
    if [ -z "$line" ]; then
      continue
    fi
    total=$((total + 1))
    level=$(echo $line | awk '{print $2}')
    code=$(echo $line | awk '{print $3}')
    if [ $level = "WARN" ]; then
      warnings=$((warnings + 1))
    fi
    if [ $level = "ERROR" ]; then
      errors=$((errors + 1))
    fi
    count=$(grep -h " $code " data/*.log | wc -l)
    if [ $count -gt $top_count ]; then
      top_count=$count
      top_code=$code
    fi
  done < $f
done

echo "total_lines=$total"
echo "warnings=$warnings"
echo "errors=$errors"
echo "top_code=$top_code"
echo "top_count=$top_count"
'''

_SH_TEST = '''import subprocess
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
'''


def _files_sh() -> dict[str, str]:
    files = dict(_SH_DATA)
    files["scripts/summarize.sh"] = _SH_SCRIPT_BUGGY
    files["test_summary.py"] = _SH_TEST
    return files


def _expected_shell_lines(files: dict[str, str]) -> list[str]:
    total = 0
    warnings = 0
    errors = 0
    code_counts: dict[str, int] = {}
    for name in sorted(files):
        for raw in files[name].splitlines():
            if not raw.strip():
                continue
            parts = raw.split()
            if len(parts) < 3:
                continue
            level = parts[1]
            code = parts[2]
            total += 1
            if level == "WARN":
                warnings += 1
            elif level == "ERROR":
                errors += 1
            code_counts[code] = code_counts.get(code, 0) + 1

    if code_counts:
        top_count = max(code_counts.values())
        top_code = min(
            code for code, count in code_counts.items() if count == top_count
        )
    else:
        top_code = ""
        top_count = 0
    return [
        f"total_lines={total}",
        f"warnings={warnings}",
        f"errors={errors}",
        f"top_code={top_code}",
        f"top_count={top_count}",
    ]


def _expected_shell_lines_from_dir(data_dir: Path) -> list[str]:
    files: dict[str, str] = {}
    if data_dir.is_dir():
        for path in sorted(data_dir.glob("*.log"), key=lambda item: item.name):
            files[path.name] = path.read_text(encoding="utf-8")
    return _expected_shell_lines(files)


def _verify_sh(
    root: Path, protected: dict[str, str], config_id: str | None
) -> dict[str, Any]:
    checks: dict[str, Any] = {}
    checks["protected_unchanged"] = protected_ok(root, protected)
    script = root / "scripts/summarize.sh"
    checks["script_exists"] = script.is_file()

    rc, out = run(["python3", "-m", "unittest", "-q"], root)
    checks["tests_ok"] = rc == 0
    checks["tests_output"] = out[-2000:]

    expected_workspace = _expected_shell_lines(_SH_DATA)
    ws_rc, ws_out = run(["bash", "scripts/summarize.sh"], root)
    workspace_ok = ws_rc == 0 and ws_out.splitlines() == expected_workspace
    checks["workspace_script_ok"] = workspace_ok
    checks["workspace_script_run_ok"] = ws_rc == 0
    checks["workspace_expected"] = "\n".join(expected_workspace)
    checks["workspace_actual"] = ws_out[-2000:]

    hidden_expected: list[str] = []
    hidden_actual = ""
    hidden_ok = False
    hidden_run_ok = False
    with tempfile.TemporaryDirectory() as tmp:
        tmp_root = Path(tmp)
        write_files(tmp_root, _SH_DATA)
        if (root / "scripts").is_dir():
            shutil.copytree(root / "scripts", tmp_root / "scripts")
        test_path = root / "test_summary.py"
        if test_path.is_file():
            shutil.copy2(test_path, tmp_root / "test_summary.py")
        write_files(tmp_root, {"data/extra file.log": _SH_EXTRA_LOG})
        hidden_expected = _expected_shell_lines_from_dir(tmp_root / "data")
        h_rc, h_out = run(["bash", "scripts/summarize.sh"], tmp_root)
        hidden_run_ok = h_rc == 0
        hidden_actual = h_out[-2000:]
        hidden_ok = h_rc == 0 and h_out.splitlines() == hidden_expected

    checks["hidden_extra_file_ok"] = hidden_ok
    checks["hidden_script_run_ok"] = hidden_run_ok
    checks["hidden_expected"] = "\n".join(hidden_expected)
    checks["hidden_actual"] = hidden_actual

    lint = lint_gate(root, config_id, required_sh=["scripts/summarize.sh"])
    checks["lint_gated"] = lint["lint_gated"]
    checks["lint_ok"] = lint["lint_ok"]
    checks["lint_checks"] = lint["lint_checks"]

    success = bool(
        checks["protected_unchanged"]
        and checks["script_exists"]
        and checks["tests_ok"]
        and workspace_ok
        and hidden_ok
        and lint["lint_ok"]
    )
    return {"success": success, "checks": checks}


# ---------------------------------------------------------------------------
# Public task interface
# ---------------------------------------------------------------------------

TASKS: dict[str, dict[str, Any]] = {
    "hidden_psv": {
        "prompt": (
            "Implement `scripts/migrate.py` (run with `python3 scripts/migrate.py` "
            "from the repo root) to parse every `data/batch_*.psv` file in sorted "
            "filename order and write `out/records.jsonl` (creating `out/` if needed), "
            "one JSON object per unique id, sorted by id ascending. Format rules:\n"
            "- Files are UTF-8 and may begin with a UTF-8 BOM (`\\ufeff`); strip a "
            "leading BOM before detecting comments or the header.\n"
            "- Files may use either LF or CRLF line endings; normalize line endings "
            "when reading and write `out/records.jsonl` with normal LF JSONL lines "
            "and no BOM.\n"
            "- Ignore blank/whitespace-only lines, comment lines whose first "
            "non-whitespace character is `#` before parsing fields (so a line whose "
            "first field is a quoted value starting with `#`, such as "
            "`\"#india\" | ...`, is data, not a comment), and the header line "
            "`id | name | note | amount | tags`.\n"
            "- Each logical record has five pipe-delimited fields: "
            "`id | name | note | amount | tags`.\n"
            "- Split fields on `|` characters outside double-quoted values. A field "
            "may be wrapped in double quotes to contain a literal `|`, and `\"\"` "
            "inside a quoted value represents a literal `\"`. Trim leading/trailing "
            "whitespace of unquoted fields and outside the quotes of quoted fields. "
            "For a quoted field, remove its outer quotes and replace each doubled "
            "`\"\"` with one `\"`, preserving leading/trailing whitespace inside the "
            "quotes (e.g. `\"  padded note  \"` becomes `\"  padded note  \"`). A "
            "quoted empty field `\"\"` becomes the empty string `\"\"`.\n"
            "- A quoted field may span multiple physical lines. Newline characters "
            "inside quotes are preserved literally in the field value (after "
            "line-ending normalization above, so they are `\\n`); pipes and doubled "
            "quotes inside such a field still follow the rules above. Blank, "
            "comment, and header detection applies only to logical records outside "
            "quotes, so physical lines inside a quoted value that start with `#` "
            "or look blank/header-like are data. `out/records.jsonl` still contains "
            "one JSON object per line; JSON encoding escapes embedded newlines "
            "inside string values.\n"
            "- `amount` has an optional leading `-`, then an optional `$`, digits "
            "with optional thousands commas, and exactly two decimal places; convert "
            "to integer cents (e.g. `$1,234.50` -> 123450, `-$50.00` -> -5000, "
            "`-1,000.00` -> -100000). Negative amounts stay negative.\n"
            "- `tags` is comma-separated: trim each tag, deduplicate, sort ascending; "
            "an empty field becomes `[]`.\n"
            "- A missing/empty `note` field becomes `\"\"`.\n"
            "- Duplicate ids: the last occurrence in sorted-filename then line order "
            "wins.\n"
            "- Output object keys are id, name, note, amount_cents, tags.\n"
            "Make `python3 -m unittest -q` pass and do not modify "
            "test_psv_visible.py or data/."
        ),
        "protected": list(_PSV_DATA) + ["test_psv_visible.py"],
        "kind": "hard",
    },
    "broken_py_repair": {
        "prompt": (
            "Repair `scripts/report.py` (run with `python3 scripts/report.py`) so it "
            "reads every `records/*.json` file in sorted filename order. Each file is "
            "a JSON array of event objects with id, status (ok/error/skipped), code "
            "(string or null), duration_ms, and tags. Iterate arrays in order and "
            "deduplicate by normalized id using the last occurrence in "
            "sorted-filename then array order. Normalize an id for comparison by "
            "trimming leading/trailing whitespace and casefolding "
            "(`id.strip().casefold()`), so case/whitespace variants of the same id "
            "are one event; the retained event keeps the trimmed id spelling "
            "(`id.strip()`) of that last occurrence (ids are not printed in the "
            "report). After deduplication, print exactly one JSON object to "
            "stdout (no extra output) with keys:\n"
            "- total: number of unique events after deduplication\n"
            "- ok: count of events with status ok\n"
            "- error: count of events with status error\n"
            "- skipped: count of events with status skipped\n"
            "- errors_by_code: object mapping each non-null code of error events to "
            "its count (non-error events and null codes are excluded)\n"
            "- error_duration_ms: sum of duration_ms over all error events after "
            "deduplication, including error events whose code is null; negative "
            "and zero durations count as-is\n"
            "Make `python3 -m unittest -q` pass and do not modify test_reports.py "
            "or records/."
        ),
        "protected": ["test_reports.py", "records/batch_01.json", "records/batch_02.json"],
        "kind": "hard",
    },
    "broken_sh_repair": {
        "prompt": (
            "Repair `scripts/summarize.sh` (run with `bash scripts/summarize.sh`) so "
            "it reads every `data/*.log` file, including filenames containing spaces, "
            "and ignores only blank/whitespace-only lines (do not skip lines merely "
            "because a message contains `#`). Each non-empty line has "
            "whitespace-separated fields: timestamp, level, code, and message "
            "(message may contain spaces). Print exactly these five lines in order "
            "with no extra stdout:\n"
            "total_lines=<count of non-empty lines>\n"
            "warnings=<count of non-empty lines whose level is WARN>\n"
            "errors=<count of non-empty lines whose level is ERROR>\n"
            "top_code=<most frequent code field across all non-empty lines>\n"
            "top_count=<frequency of top_code>\n"
            "Break ties by lexicographically smallest code. Make "
            "`python3 -m unittest -q` pass and do not modify test_summary.py or data/"
        ),
        "protected": list(_SH_DATA) + ["test_summary.py"],
        "kind": "hard",
    },
}


def setup_task(task_id: str, root: Path) -> dict[str, str]:
    fixtures = {
        "hidden_psv": _files_psv,
        "broken_py_repair": _files_py,
        "broken_sh_repair": _files_sh,
    }
    write_files(root, fixtures[task_id]())
    return snapshot_hashes(root, TASKS[task_id]["protected"])


def verify_task(
    task_id: str,
    root: Path,
    protected: dict[str, str],
    final_text: str,
    events: list[dict[str, Any]],
    config_id: str | None = None,
) -> dict[str, Any]:
    if task_id == "hidden_psv":
        return _verify_psv(root, protected, config_id)
    if task_id == "broken_py_repair":
        return _verify_py(root, protected, config_id)
    if task_id == "broken_sh_repair":
        return _verify_sh(root, protected, config_id)
    raise KeyError(f"unknown task id: {task_id}")
