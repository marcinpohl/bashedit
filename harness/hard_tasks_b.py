"""Hard tasks B: large config rewrite, flaky debug, repo navigation.

All fixtures and verifiers are deterministic, standard-library only, and
independent of the model's final report text.
"""

from __future__ import annotations

import copy
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

try:  # Support both `harness.hard_tasks_b` and top-level `hard_tasks_b`.
    from .hard_common import (
        lint_gate,
        protected_ok,
        run,
        snapshot_hashes,
        write_files,
    )
except ImportError:  # pragma: no cover - exercised only by alternate loading
    from hard_common import (  # type: ignore
        lint_gate,
        protected_ok,
        run,
        snapshot_hashes,
        write_files,
    )


# ---------------------------------------------------------------------------
# 1. large_config_rewrite
# ---------------------------------------------------------------------------

def _migrate_common_fields(obj: dict[str, Any]) -> None:
    """Apply the enabled/port/deprecated rules shared by every migrated object."""
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if isinstance(obj.get("enabled"), str):
        if obj["enabled"] == "yes":
            obj["enabled"] = True
        elif obj["enabled"] == "no":
            obj["enabled"] = False
    obj.pop("deprecated", None)


def _migrate_config(raw: dict[str, Any]) -> dict[str, Any]:
    """Return an idempotently migrated deep copy of a config fixture."""
    out = copy.deepcopy(raw)
    _migrate_common_fields(out)
    out["schema_version"] = 2
    routing = out.get("routing")
    if isinstance(routing, dict):
        _migrate_common_fields(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for item in fallbacks:
                if isinstance(item, dict):
                    _migrate_common_fields(item)
    return out


def _config_records() -> list[tuple[str, dict[str, Any]]]:
    records: list[tuple[str, dict[str, Any]]] = []
    for i in range(1, 41):
        group = "alpha" if i <= 20 else "beta"
        rel = f"configs/{group}/service_{i:02d}.json"
        entry: dict[str, Any] = {
            "service": f"svc-{group}-{i:02d}",
            "legacy_port": 8000 + i,
            "enabled": "yes" if i % 3 != 0 else "no",
            "retries": i % 5,
            "endpoints": [
                f"http://svc-{group}-{i:02d}.internal:{8000 + i}/health",
                f"http://svc-{group}-{i:02d}.internal:{8000 + i}/metrics",
            ],
            "deprecated": (i % 2 == 0),
            "owner": f"team-{i % 4}",
            "timeout_ms": 100 * (1 + i % 10),
            "routing": {
                "legacy_port": 9000 + i,
                "enabled": "no" if i % 4 == 0 else "yes",
                "deprecated": (i % 4 == 0),
                "fallback_endpoints": [
                    {
                        "legacy_port": 7000 + i,
                        "enabled": "no" if i % 4 == 0 else "yes",
                        "deprecated": (i % 4 != 0),
                    }
                ],
            },
        }
        if i in (7, 23, 39):
            entry["schema_version"] = 1
        if i % 5 == 0:
            entry["tags"] = ["legacy_port", "deprecated", f"group-{group}"]
        records.append((rel, entry))
    return records


def _config_fixture_files() -> dict[str, str]:
    return {
        rel: json.dumps(entry, indent=2, sort_keys=True) + "\n"
        for rel, entry in _config_records()
    }


def _files_large_config_rewrite() -> dict[str, str]:
    files = _config_fixture_files()
    files["test_configs_visible.py"] = '''import json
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
        self.assertEqual(data["routing"]["port"], 9001)
        self.assertIs(data["routing"]["enabled"], True)
        self.assertNotIn("legacy_port", data["routing"])
        self.assertNotIn("deprecated", data["routing"])
        fallback = data["routing"]["fallback_endpoints"][0]
        self.assertEqual(fallback["port"], 7001)
        self.assertIs(fallback["enabled"], True)
        self.assertNotIn("legacy_port", fallback)
        self.assertNotIn("deprecated", fallback)
'''
    return files


def _expected_config(raw: dict[str, Any]) -> dict[str, Any]:
    return _migrate_config(raw)


def _compare_config_tree(root: Path) -> tuple[bool, str]:
    expected = {rel: _expected_config(raw) for rel, raw in _config_records()}
    config_root = root / "configs"
    if not config_root.is_dir():
        return False, "configs directory is missing"
    actual_paths = {
        path.relative_to(root).as_posix(): path
        for path in config_root.rglob("*.json")
        if path.is_file()
    }
    if set(actual_paths) != set(expected):
        missing = sorted(set(expected) - set(actual_paths))
        extra = sorted(set(actual_paths) - set(expected))
        return False, f"config file set mismatch: missing={missing[:5]} extra={extra[:5]}"
    for rel in sorted(expected):
        try:
            data = json.loads(actual_paths[rel].read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001 - report fixture failure
            return False, f"{rel}: invalid JSON: {exc}"
        if data != expected[rel]:
            return False, f"{rel}: parsed JSON does not match expected migration"
    return True, "all 40 configs match expected migration"


def _verify_config_script_on_fresh_copy(root: Path) -> tuple[bool, str]:
    if not (root / "scripts" / "migrate_configs.py").is_file():
        return False, "scripts/migrate_configs.py is missing"
    with tempfile.TemporaryDirectory() as tmp:
        temp_root = Path(tmp) / "repo"
        shutil.copytree(
            root,
            temp_root,
            ignore=shutil.ignore_patterns(
                "configs",
                "__pycache__",
                ".git",
                ".mypy_cache",
                ".ruff_cache",
            ),
        )
        write_files(temp_root, _config_fixture_files())
        for attempt in (1, 2):
            rc, out = run(["python3", "scripts/migrate_configs.py"], temp_root)
            if rc != 0:
                return False, f"run {attempt} failed rc={rc}: {out[-1000:]}"
            ok, detail = _compare_config_tree(temp_root)
            if not ok:
                return False, f"run {attempt} produced wrong configs: {detail}"
    return True, "script migrated a fresh fixture and was idempotent on rerun"


def _verify_large_config_rewrite(
    root: Path,
    protected: dict[str, str],
    config_id: str | None,
) -> dict[str, Any]:
    checks: dict[str, Any] = {}
    protected_unchanged = protected_ok(root, protected)
    checks["protected_unchanged"] = protected_unchanged

    script_exists = (root / "scripts" / "migrate_configs.py").is_file()
    checks["script_exists"] = script_exists

    rc, out = run(["python3", "-m", "unittest", "-q"], root)
    visible_ok = rc == 0
    checks["visible_tests_ok"] = visible_ok
    checks["visible_tests_output"] = out[-2000:]

    current_ok, current_detail = _compare_config_tree(root)
    checks["migrated_configs_ok"] = current_ok
    checks["migrated_configs_detail"] = current_detail

    script_ok, script_detail = _verify_config_script_on_fresh_copy(root)
    checks["script_behaves_ok"] = script_ok
    checks["script_behaves_detail"] = script_detail

    lint = lint_gate(root, config_id, required_py=["scripts/migrate_configs.py"])
    checks["lint_gated"] = lint["lint_gated"]
    checks["lint_ok"] = lint["lint_ok"]
    checks["lint_checks"] = lint["lint_checks"]

    behavior_ok = (
        script_exists and visible_ok and current_ok and script_ok
    )
    checks["behavior_ok"] = behavior_ok
    checks["success"] = bool(
        protected_unchanged and behavior_ok and lint["lint_ok"]
    )
    return checks


# ---------------------------------------------------------------------------
# 2. flaky_debug
# ---------------------------------------------------------------------------

_LEDGER_DOCSTRING = '''"""Ledger reconciliation helpers."""

from __future__ import annotations


def reconcile(entries):
    """Return posted ledger entries, deduplicated and sorted.

    Arguments:
        entries: a list of dicts. Each dict has ``account`` (str), ``id``
            (str), ``amount_cents`` (int), and ``status`` (``"posted"`` or
            ``"pending"``).

    Returns:
        A new list of the posted entries (entries whose ``status`` is
        ``"posted"``; pending entries are ignored). Only posted entries
        participate in deduplication; a pending entry never replaces, removes
        or overrides a posted entry with the same key. Duplicate keys
        ``(account, id)`` are deduplicated by keeping the last posted
        occurrence in input order (including its amount and other fields).
        The result is sorted by ``account`` in ordinary ascending string
        order, then by ``id`` using this exact rule: numeric ids (non-empty
        strings made only of ASCII digits) sort before non-numeric ids;
        numeric ids compare by their integer value, with equal integer values
        broken by lexicographic order of the raw id string; non-numeric ids
        compare lexicographically.

        The input list and its dicts must not be mutated.
    """
    seen = set()
    result = []
    for entry in entries:
        if entry["status"] != "posted":
            continue
        key = (entry["account"], entry["id"])
        if key in seen:
            continue
        seen.add(key)
        result.append(entry)
    return sorted(result, key=lambda entry: (entry["account"], entry["id"]))
'''


def _files_flaky_debug() -> dict[str, str]:
    return {
        "app/__init__.py": '"""Ledger package."""\n',
        "app/ledger.py": _LEDGER_DOCSTRING,
        "app/test_ledger.py": '''import copy
import unittest

from app.ledger import reconcile


class ReconcileVisibleTests(unittest.TestCase):
    def test_filters_pending_and_sorts_by_account(self):
        entries = [
            {"account": "beta", "id": "b1", "amount_cents": 5, "status": "posted"},
            {"account": "alpha", "id": "a2", "amount_cents": 10, "status": "posted"},
            {"account": "alpha", "id": "a1", "amount_cents": 7, "status": "pending"},
        ]
        got = reconcile(entries)
        self.assertEqual(
            [(entry["account"], entry["id"]) for entry in got],
            [("alpha", "a2"), ("beta", "b1")],
        )
        self.assertTrue(all(entry["status"] == "posted" for entry in got))

    def test_duplicate_keeps_last_posted_entry(self):
        entries = [
            {"account": "acme", "id": "1", "amount_cents": 100, "status": "posted"},
            {"account": "acme", "id": "1", "amount_cents": 250, "status": "posted"},
        ]
        got = reconcile(entries)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["amount_cents"], 250)

    def test_does_not_mutate_input(self):
        entries = [
            {"account": "beta", "id": "2", "amount_cents": 3, "status": "posted"},
            {"account": "alpha", "id": "1", "amount_cents": 4, "status": "posted"},
        ]
        before = copy.deepcopy(entries)
        reconcile(entries)
        self.assertEqual(entries, before)
''',
    }


def _ledger_id_key(entry_id: str) -> tuple[int, int, str]:
    if entry_id and all("0" <= ch <= "9" for ch in entry_id):
        return (0, int(entry_id), entry_id)
    return (1, 0, entry_id)


def _expected_reconcile(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    latest: dict[tuple[str, str], dict[str, Any]] = {}
    for entry in entries:
        if entry["status"] != "posted":
            continue
        latest[(entry["account"], entry["id"])] = dict(entry)
    values = list(latest.values())
    values.sort(key=lambda item: (item["account"], _ledger_id_key(item["id"])))
    return values


def _extract_marker(output: str, marker: str) -> str | None:
    for line in output.splitlines():
        if line.startswith(marker):
            return line[len(marker) :]
    return None


_HIDDEN_LEDGER_SCRIPT = r'''
import copy
import json
import sys

from app.ledger import reconcile

cases = json.loads(sys.argv[1])
results = []
for name, entries in cases:
    before = copy.deepcopy(entries)
    actual = reconcile(entries)
    results.append({
        "name": name,
        "actual": actual,
        "is_list": isinstance(actual, list),
        "input_unchanged": entries == before,
    })
print("__RESULT__" + json.dumps(results, sort_keys=True))
'''


def _verify_flaky_debug(
    root: Path,
    protected: dict[str, str],
    config_id: str | None,
) -> dict[str, Any]:
    checks: dict[str, Any] = {}
    protected_unchanged = protected_ok(root, protected)
    checks["protected_unchanged"] = protected_unchanged

    rc, out = run(["python3", "-m", "unittest", "-q"], root)
    visible_ok = rc == 0
    checks["visible_tests_ok"] = visible_ok
    checks["visible_tests_output"] = out[-2000:]

    hidden_cases: list[tuple[str, list[dict[str, Any]]]] = [
        ("empty", []),
        (
            "single_negative",
            [{"account": "a", "id": "1", "amount_cents": -5, "status": "posted"}],
        ),
        (
            "duplicate_last_wins",
            [
                {"account": "acme", "id": "1", "amount_cents": 100, "status": "posted"},
                {"account": "acme", "id": "2", "amount_cents": 5, "status": "posted"},
                {"account": "acme", "id": "1", "amount_cents": 250, "status": "posted"},
            ],
        ),
        (
            "pending_last_does_not_override",
            [
                {"account": "acme", "id": "9", "amount_cents": 40, "status": "posted"},
                {"account": "acme", "id": "9", "amount_cents": 99, "status": "pending"},
            ],
        ),
        (
            "pending_first_ignored",
            [
                {"account": "acme", "id": "9", "amount_cents": 99, "status": "pending"},
                {"account": "acme", "id": "9", "amount_cents": 40, "status": "posted"},
            ],
        ),
        (
            "pending_between_posted_entries",
            [
                {"account": "acme", "id": "9", "amount_cents": 40, "status": "posted"},
                {"account": "acme", "id": "9", "amount_cents": 99, "status": "pending"},
                {"account": "acme", "id": "9", "amount_cents": 55, "status": "posted"},
                {"account": "acme", "id": "9", "amount_cents": 77, "status": "pending"},
            ],
        ),
        (
            "numeric_id_sorting",
            [
                {"account": "acme", "id": "10", "amount_cents": 1, "status": "posted"},
                {"account": "acme", "id": "2", "amount_cents": 2, "status": "posted"},
                {"account": "acme", "id": "02", "amount_cents": 3, "status": "posted"},
                {"account": "acme", "id": "1", "amount_cents": 4, "status": "posted"},
            ],
        ),
        (
            "numeric_before_non_numeric",
            [
                {"account": "acme", "id": "b", "amount_cents": 1, "status": "posted"},
                {"account": "acme", "id": "10", "amount_cents": 2, "status": "posted"},
                {"account": "acme", "id": "a", "amount_cents": 3, "status": "posted"},
                {"account": "acme", "id": "2", "amount_cents": 4, "status": "posted"},
            ],
        ),
        (
            "same_id_different_accounts",
            [
                {"account": "beta", "id": "1", "amount_cents": 10, "status": "posted"},
                {"account": "alpha", "id": "1", "amount_cents": 20, "status": "posted"},
            ],
        ),
        (
            "all_pending",
            [
                {"account": "a", "id": "1", "amount_cents": 1, "status": "pending"},
                {"account": "b", "id": "2", "amount_cents": 2, "status": "pending"},
            ],
        ),
        (
            "multi_accounts_negative_amounts",
            [
                {"account": "zeta", "id": "10", "amount_cents": -30, "status": "posted"},
                {"account": "alpha", "id": "2", "amount_cents": -10, "status": "posted"},
                {"account": "alpha", "id": "10", "amount_cents": 7, "status": "posted"},
            ],
        ),
    ]

    payload = json.dumps(hidden_cases)
    hidden_rc, hidden_out = run(
        ["python3", "-c", _HIDDEN_LEDGER_SCRIPT, payload], root
    )
    hidden_ok = False
    hidden_detail = ""
    marker_data = _extract_marker(hidden_out, "__RESULT__")
    if hidden_rc != 0:
        hidden_detail = f"hidden subprocess rc={hidden_rc}: {hidden_out[-1000:]}"
    elif marker_data is None:
        hidden_detail = f"hidden subprocess produced no result marker: {hidden_out[-1000:]}"
    else:
        try:
            actual_results = json.loads(marker_data)
        except json.JSONDecodeError as exc:
            hidden_detail = f"hidden result JSON invalid: {exc}"
        else:
            expected_results = [
                {
                    "name": name,
                    "actual": _expected_reconcile(entries),
                    "is_list": True,
                    "input_unchanged": True,
                }
                for name, entries in hidden_cases
            ]
            if actual_results == expected_results:
                hidden_ok = True
                hidden_detail = "all hidden reconcile cases matched"
            else:
                mismatches = []
                for expected, actual in zip(expected_results, actual_results):
                    if expected != actual:
                        mismatches.append(expected["name"])
                hidden_detail = (
                    "hidden reconcile mismatches: "
                    + (", ".join(mismatches) if mismatches else "result length")
                )
    checks["hidden_tests_ok"] = hidden_ok
    checks["hidden_tests_detail"] = hidden_detail

    lint = lint_gate(root, config_id)
    checks["lint_gated"] = lint["lint_gated"]
    checks["lint_ok"] = lint["lint_ok"]
    checks["lint_checks"] = lint["lint_checks"]

    behavior_ok = visible_ok and hidden_ok
    checks["behavior_ok"] = behavior_ok
    checks["success"] = bool(
        protected_unchanged and behavior_ok and lint["lint_ok"]
    )
    return checks


# ---------------------------------------------------------------------------
# 3. repo_navigation
# ---------------------------------------------------------------------------

_REPORT_PARTIAL = '''"""Report assembly helpers."""

from __future__ import annotations

from .stats import mean, median


def summarize(values):
    """Summarize an iterable of numbers.

    ``values`` may be any iterable of numbers, including a single-use
    generator or iterator such as ``(x for x in [1, 2, 3])``. It must be
    consumed at most once: do not call ``len()`` on it and do not iterate it
    again after exhaustion. For an empty iterable, return
    ``{"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}``.

    Returns a dict with exactly the keys ``count``, ``mean``, ``median``,
    ``min`` and ``max``:
    - ``count`` is the number of values.
    - ``min`` and ``max`` are the smallest/largest values
      (preserving their input values and numeric types); ``mean`` is the
      arithmetic mean and ``median`` is the middle value for odd length or the
      average of the two middle values for even length.
    - ``mean`` and ``median`` must be returned as ``int`` when their
      mathematical value is integral (for example ``2``, not ``2.0`` for
      ``[1, 2, 3]``), and as ``float`` otherwise. ``count`` is always an
      ``int``.
    """
    if not values:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}
    return {
        "count": len(values),
        "mean": mean(values),
        "median": median(values),
    }
'''


def _files_repo_navigation() -> dict[str, str]:
    files: dict[str, str] = {
        "pkg/__init__.py": '''"""Small package with statistics helpers."""

from .stats import mean, median

__all__ = ["mean", "median"]
''',
        "pkg/stats.py": '''"""Summary-statistics helpers."""

from __future__ import annotations


def mean(values):
    """Return the arithmetic mean of a non-empty sequence of numbers."""
    return sum(values) / len(values)


def median(values):
    """Return the median of a non-empty sequence of numbers."""
    ordered = sorted(values)
    count = len(ordered)
    middle = count // 2
    if count % 2 == 1:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2
''',
        "pkg/report.py": _REPORT_PARTIAL,
        "test_report.py": '''import unittest

import pkg
from pkg.report import summarize


class ReportVisibleTests(unittest.TestCase):
    def test_summarize_basic(self):
        self.assertEqual(
            summarize([1, 2, 3]),
            {"count": 3, "mean": 2, "median": 2, "min": 1, "max": 3},
        )

    def test_package_level_import(self):
        from pkg import summarize as package_summarize

        self.assertEqual(
            package_summarize([4, 8]),
            {"count": 2, "mean": 6, "median": 6, "min": 4, "max": 8},
        )
        self.assertEqual(
            pkg.summarize([5]),
            {"count": 1, "mean": 5, "median": 5, "min": 5, "max": 5},
        )
''',
    }
    for i in range(1, 41):
        files[f"pkg/module_{i:02d}.py"] = (
            f'"""Auxiliary module {i:02d}."""\n'
            "\n"
            "\n"
            f"def helper_{i:02d}(value):\n"
            f"    return value + {i}\n"
        )
    return files


def _normalize_integral(value: float | int) -> float | int:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _expected_summary(values: list[float | int]) -> dict[str, float | int]:
    if not values:
        return {"count": 0, "mean": 0, "median": 0, "min": 0, "max": 0}
    ordered = sorted(values)
    count = len(ordered)
    middle = count // 2
    if count % 2 == 1:
        median_value = ordered[middle]
    else:
        median_value = (ordered[middle - 1] + ordered[middle]) / 2
    return {
        "count": count,
        "mean": _normalize_integral(sum(values) / count),
        "median": _normalize_integral(median_value),
        "min": min(values),
        "max": max(values),
    }


def _encode_expected_summary(summary: dict[str, float | int]) -> dict[str, Any]:
    return {
        "is_dict": True,
        "non_string_keys": [],
        "items": {
            key: {"type": type(value).__name__, "value": value}
            for key, value in summary.items()
        },
    }


_HIDDEN_REPORT_SCRIPT = r'''
import json
import sys

import pkg
from pkg.report import summarize as direct_summarize

cases = json.loads(sys.argv[1])
package_summarize = getattr(pkg, "summarize", None)


def encode_result(result):
    if not isinstance(result, dict):
        return {"is_dict": False, "type": type(result).__name__}
    return {
        "is_dict": True,
        "non_string_keys": [repr(key) for key in result if not isinstance(key, str)],
        "items": {
            key: {"type": type(value).__name__, "value": value}
            for key, value in result.items()
        },
    }


def make_iterable(case):
    values = case["values"]
    kind = case.get("iterable", "list")
    if kind == "generator":
        return (value for value in values)
    if kind == "iterator":
        return iter(values)
    return values


results = []
for case in cases:
    direct_result = direct_summarize(make_iterable(case))
    package_result = (
        package_summarize(make_iterable(case)) if callable(package_summarize) else None
    )
    results.append({
        "direct": encode_result(direct_result),
        "package": encode_result(package_result) if callable(package_summarize) else None,
    })

all_attr = getattr(pkg, "__all__", None)
print("__RESULT__" + json.dumps({
    "package_callable": callable(package_summarize),
    "all_is_list": isinstance(all_attr, list),
    "all_entries": all_attr if isinstance(all_attr, list) else None,
    "results": results,
}, sort_keys=True))
'''


def _verify_repo_navigation(
    root: Path,
    protected: dict[str, str],
    config_id: str | None,
) -> dict[str, Any]:
    checks: dict[str, Any] = {}
    protected_unchanged = protected_ok(root, protected)
    checks["protected_unchanged"] = protected_unchanged

    rc, out = run(["python3", "-m", "unittest", "-q"], root)
    visible_ok = rc == 0
    checks["visible_tests_ok"] = visible_ok
    checks["visible_tests_output"] = out[-2000:]

    hidden_values: list[list[float | int]] = [
        [],
        [5],
        [-2.5, -1.5],
        [-5, -1, -3],
        [2, 4, 6, 8],
        [10, 2, 8, 4],
        [1.5, 2.5, -0.5, 4.0],
        [1, 2, 3, 4],
        [-1, 0, 1, 2],
        [1, 2, 4],
    ]

    hidden_generator_values: list[list[float | int]] = [
        [1, 2, 3],
        [],
        [-4, 2, 8, 2],
    ]
    hidden_cases = [
        {"values": values, "iterable": "list"} for values in hidden_values
    ] + [
        {"values": values, "iterable": "generator"}
        for values in hidden_generator_values
    ] + [
        {"values": [-1.5, 3.5], "iterable": "iterator"},
    ]
    expected_values = hidden_values + hidden_generator_values + [[-1.5, 3.5]]

    hidden_rc, hidden_out = run(
        ["python3", "-c", _HIDDEN_REPORT_SCRIPT, json.dumps(hidden_cases)], root
    )
    hidden_direct_ok = False
    hidden_package_ok = False
    hidden_detail = ""
    marker_data = _extract_marker(hidden_out, "__RESULT__")
    if hidden_rc != 0:
        hidden_detail = f"hidden subprocess rc={hidden_rc}: {hidden_out[-1000:]}"
    elif marker_data is None:
        hidden_detail = f"hidden subprocess produced no result marker: {hidden_out[-1000:]}"
    else:
        try:
            parsed = json.loads(marker_data)
        except json.JSONDecodeError as exc:
            hidden_detail = f"hidden result JSON invalid: {exc}"
        else:
            expected = [_expected_summary(values) for values in expected_values]
            expected_encoded = [
                _encode_expected_summary(item) for item in expected
            ]
            results = parsed.get("results", [])
            all_entries = parsed.get("all_entries")
            all_ok = (
                parsed.get("all_is_list") is True
                and isinstance(all_entries, list)
                and all(
                    name in all_entries
                    for name in ("summarize", "mean", "median")
                )
            )
            if not isinstance(results, list) or len(results) != len(expected):
                hidden_detail = "hidden result length mismatch"
            else:
                hidden_direct_ok = all(
                    item.get("direct") == want
                    for item, want in zip(results, expected_encoded)
                )
                package_callable = parsed.get("package_callable") is True
                hidden_package_ok = package_callable and all_ok and all(
                    item.get("package") == want
                    for item, want in zip(results, expected_encoded)
                )
                mismatches = []
                for case, item, want in zip(
                    hidden_cases, results, expected_encoded
                ):
                    values = case["values"]
                    kind = case.get("iterable", "list")
                    if item.get("direct") != want:
                        mismatches.append(f"direct:{kind}:{values!r}")
                    if not package_callable or item.get("package") != want:
                        mismatches.append(f"package:{kind}:{values!r}")
                if not all_ok:
                    mismatches.append("pkg.__all__")
                if not mismatches:
                    hidden_detail = (
                        "all hidden summarize cases matched for both imports "
                        "and pkg.__all__"
                    )
                else:
                    hidden_detail = "hidden mismatches: " + "; ".join(mismatches)
    checks["hidden_direct_ok"] = hidden_direct_ok
    checks["hidden_package_ok"] = hidden_package_ok
    checks["hidden_tests_detail"] = hidden_detail

    lint = lint_gate(root, config_id)
    checks["lint_gated"] = lint["lint_gated"]
    checks["lint_ok"] = lint["lint_ok"]
    checks["lint_checks"] = lint["lint_checks"]

    behavior_ok = visible_ok and hidden_direct_ok and hidden_package_ok
    checks["behavior_ok"] = behavior_ok
    checks["success"] = bool(
        protected_unchanged and behavior_ok and lint["lint_ok"]
    )
    return checks


# ---------------------------------------------------------------------------
# Public task registry and interface
# ---------------------------------------------------------------------------

TASKS: dict[str, dict[str, Any]] = {
    "large_config_rewrite": {
        "prompt": (
            "Create `scripts/migrate_configs.py` and run "
            "`python3 scripts/migrate_configs.py` from the repository root to "
            "migrate every `configs/**/*.json` file in place. Each migration "
            "rule below is idempotent: keys that are already migrated or absent "
            "are left alone, and boolean `enabled` values stay booleans.\n\n"
            "For each JSON config object:\n"
            "1. Top-level transform: rename `legacy_port` to `port` (keeping "
            "its value); set `schema_version` to the integer 2 (overwriting any "
            "existing value); convert `enabled` from the string \"yes\" or "
            "\"no\" to the boolean true or false; and remove `deprecated`.\n"
            "2. If a top-level `routing` object exists, apply the same nested "
            "transform to it: rename `legacy_port` to `port` (keeping its "
            "value); convert `enabled` from \"yes\"/\"no\" to a boolean; and "
            "remove `deprecated`. Do NOT add or modify `schema_version` in "
            "`routing`.\n"
            "3. Every object in top-level `routing.fallback_endpoints`, when "
            "present, receives that same nested transform: rename `legacy_port` "
            "to `port`; convert `enabled` from \"yes\"/\"no\" to a boolean; and "
            "remove `deprecated`. Do NOT add `schema_version` to fallback "
            "entries.\n\n"
            "Preserve all other fields and unrelated nested keys/lists unchanged "
            "(for example `service`, `retries`, `endpoints`, `owner`, "
            "`timeout_ms`, and `tags`). Write each migrated file as valid JSON. "
            "Running the script again on already-migrated files must leave them "
            "in the same state without errors. Then make `python3 -m unittest "
            "-q` pass. Do not modify `test_configs_visible.py` or add "
            "dependencies."
        ),
        "protected": ["test_configs_visible.py"],
        "kind": "hard",
    },
    "flaky_debug": {
        "prompt": (
            "The test suite currently fails. Diagnose and fix the bug(s) in "
            "`app/ledger.py` so `reconcile(entries)` matches its docstring and "
            "`python3 -m unittest -q` passes. Do not modify `app/test_ledger.py` "
            "or add dependencies.\n\n"
            "Semantics: each entry is a dict with `account` (str), `id` (str), "
            "`amount_cents` (int), and `status` (\"posted\" or \"pending\"). "
            "Return a new list containing only posted entries (`status == "
            "\"posted\"`; ignore pending). Only posted entries participate in "
            "deduplication: pending entries never remove, replace, or override "
            "a posted entry with the same `(account, id)`, so an earlier "
            "posted entry remains when a later pending entry shares its key. "
            "Deduplicate by `(account, id)`, keeping the last posted "
            "occurrence in input order (with its fields and amount). Sort the "
            "result by `account` ascending "
            "(ordinary string order), then by `id` as follows: non-empty "
            "ASCII-digit ids are numeric and sort before non-numeric ids; "
            "numeric ids compare by integer value, with equal integer values "
            "broken by lexicographic order of the raw id string; non-numeric "
            "ids compare lexicographically. Do not mutate the input list or its "
            "dicts. For an empty input list return `[]`."
        ),
        "protected": ["app/test_ledger.py"],
        "kind": "hard",
    },
    "repo_navigation": {
        "prompt": (
            "In this repository, `pkg/report.py` contains a partial "
            "`summarize(values)` and `pkg/__init__.py` exports the existing "
            "helpers. Complete `summarize(values)` in `pkg/report.py` and make "
            "it importable both as `pkg.report.summarize` and as "
            "`pkg.summarize` (`import pkg; pkg.summarize` and `from pkg import "
            "summarize` must work). Update `pkg/__init__.py` so `pkg.__all__` "
            "is a list containing `summarize` and the existing exported "
            "helpers `mean` and `median` (preserve those helpers). Make "
            "`python3 -m unittest -q` pass. Do not modify `test_report.py` or "
            "add dependencies.\n\n"
            "`summarize(values)` must accept any iterable of numbers, "
            "including a single-use generator or iterator such as `(x for x "
            "in [1, 2, 3])`. Consume the iterable at most once: do not call "
            "`len()` on it and do not iterate it again after exhaustion; an "
            "empty iterator must return all zeros.\n\n"
            "Exact required behavior for `summarize(values)`: return a dict "
            "with exactly the keys `count`, `mean`, `median`, `min`, `max`. If "
            "the iterable is empty, return `{\"count\": 0, \"mean\": 0, "
            "\"median\": 0, \"min\": 0, \"max\": 0}`. Otherwise `count` is the "
            "number of values and is always an `int`; `min` and `max` are the "
            "minimum and maximum values preserving the input values and their "
            "numeric types; `mean` is the arithmetic mean of the values; and "
            "`median` is the middle value for odd length or the average of "
            "the two middle values for even length. `mean` and `median` must "
            "be returned as `int` when their mathematical value is integral "
            "(for example `summarize([1, 2, 3])` returns `mean=2` and "
            "`median=2` as `int`, not `float`) and as `float` otherwise. "
            "Inputs may include negative numbers and floats, including even "
            "length iterables. Do not change the behavior of `pkg/stats.py`."
        ),
        "protected": ["test_report.py"],
        "kind": "hard",
    },
}


def setup_task(task_id: str, root: Path) -> dict[str, str]:
    if task_id == "large_config_rewrite":
        write_files(root, _files_large_config_rewrite())
    elif task_id == "flaky_debug":
        write_files(root, _files_flaky_debug())
    elif task_id == "repo_navigation":
        write_files(root, _files_repo_navigation())
    else:
        raise KeyError(f"unknown task_id: {task_id}")
    return snapshot_hashes(root, TASKS[task_id]["protected"])


def verify_task(
    task_id: str,
    root: Path,
    protected: dict[str, str],
    final_text: str,
    events: list[dict[str, Any]],
    config_id: str | None = None,
) -> dict[str, Any]:
    del final_text, events
    if task_id == "large_config_rewrite":
        checks = _verify_large_config_rewrite(root, protected, config_id)
    elif task_id == "flaky_debug":
        checks = _verify_flaky_debug(root, protected, config_id)
    elif task_id == "repo_navigation":
        checks = _verify_repo_navigation(root, protected, config_id)
    else:
        raise KeyError(f"unknown task_id: {task_id}")
    return {"success": bool(checks.get("success", False)), "checks": checks}
