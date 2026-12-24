"""Experiment definition: tasks, settings variants, and phases.

Everything is standard-library Python and deterministic.  The runner creates a
fresh copy of a task fixture for every run, invokes OMP in headless JSON mode,
and verifies the workspace afterwards.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Callable

try:
    from hard_tasks import (
        HARD_TASK_IDS,
        HARD_TASKS,
        setup_hard_task,
        verify_hard_task,
    )
except ImportError:  # Loaded as harness.experiment from the repository root.
    from harness.hard_tasks import (  # type: ignore
        HARD_TASK_IDS,
        HARD_TASKS,
        setup_hard_task,
        verify_hard_task,
    )

# ---------------------------------------------------------------------------
# Controls shared by every configuration
# ---------------------------------------------------------------------------

MODEL = "deepseek/deepseek-flash"
DEFAULT_THINKING = "auto"
DEFAULT_TOOLSET = ["bash", "edit", "read", "write", "glob", "grep"]

# Settings that are held constant unless a variant explicitly overrides them.
BASE_SETTINGS: dict[str, Any] = {
    "modelRoles": {"default": MODEL},
    "defaultThinkingLevel": DEFAULT_THINKING,
    "tools": {
        "format": "auto",          # native OpenAI-compatible tool calls
        "approvalMode": "yolo",
        "intentTracing": False,    # print mode default, pinned explicitly
        "commands": True,
        "commandDocs": "catalog",
    },
    "edit": {
        "mode": "sloppy",
        "enforceSeenLines": True,
        "fuzzyMatch": True,
        "autoRepair": {"enabled": False},
        "blackbox": {"enabled": False},
        "recoverInlineEdits": True,
    },
    "read": {
        "summarize": {"enabled": True},
        "defaultLimit": 300,
    },
    "readLineNumbers": False,
    "bashInterceptor": {"enabled": False},
    "shellMinimizer": {"enabled": True},
    "compaction": {"enabled": False, "asyncEnabled": False, "idleEnabled": False},
    "async": {"printWake": False},
    "retry": {"modelFallback": False, "fallbackChains": {}},
    "providers": {
        "cacheWarming": "off",
        "autoThinkingMaxEffort": "xhigh",
    },
    "memory": {"backend": "off"},
    "memories": {"enabled": False},
    "mnemopi": {"autoRecall": False, "autoRetain": False},
    "hindsight": {"autoRecall": False, "autoRetain": False},
    "autolearn": {"enabled": False},
    "advisor": {"enabled": False},
    "prewalk": {"enabled": False, "auto": "off"},
    "goal": {"enabled": False},
    "plan": {"defaultOnStartup": False},
    "recap": {"enabled": False},
    "todo": {"enabled": True, "reminders": True, "midRunNudges": "capped"},
    "dev": {"autoqa": False},
    "lsp": {"enabled": False, "diagnosticsOnWrite": False, "diagnosticsOnEdit": False},
    "security": {"enabled": False},
    "find": {"enabled": "off"},
    "browser": {"enabled": False},
    "computer": {"enabled": False},
    "web_search": {"enabled": False},
    "generate_image": {"enabled": False},
    "eval": {"js": False, "py": False},
    "astEdit": {"enabled": False},
    "astGrep": {"enabled": False},
    "checkpoint": {"enabled": False},
    "debug": {"enabled": False},
    "skills": {"enabled": False},
}

# Common CLI flags: strip everything that could vary between runs or touch
# the network/UI outside the measured model loop.
BASE_FLAGS = [
    "--no-title",
    "--no-extensions",
    "--no-skills",
    "--no-rules",
    "--no-context-files",
    "--no-lsp",
    "--no-pty",
    "--no-judge",
    "--no-spotlight",
    "--offline",
    "--approval-mode",
    "yolo",
    "--mode",
    "json",
    "-p",
]

# ---------------------------------------------------------------------------
# Configuration variants
# ---------------------------------------------------------------------------

def _cfg(
    *,
    description: str,
    settings: dict[str, Any] | None = None,
    thinking: str | None = None,
    tools: list[str] | None = None,
    env: dict[str, str] | None = None,
    append_system_prompt: str | None = None,
) -> dict[str, Any]:
    return {
        "description": description,
        "settings": settings or {},
        "thinking": thinking,
        "tools": tools or list(DEFAULT_TOOLSET),
        "env": env or {},
        "append_system_prompt": append_system_prompt,
    }


PLAYBOOK = (
    "Tool-use discipline: inspect with read/grep/glob before editing. "
    "Use the edit tool for source changes; do not edit files with shell redirection, "
    "sed -i, or Python one-liners. Batch independent reads and put all edits to one "
    "file in a single edit call. Run the relevant test command after editing, and stop "
    "once the requested task is verified. Do not create TODO lists or narrate every step."
)

UGREP_PREFS = (
    "Tool preferences for this task: For searching file contents, run `ugrep` through "
    "the bash tool (for example `ugrep -rn 'pattern' .`); prefer `ugrep` over the grep/rg "
    "shell builtins and over broad recursive reads. Use the read tool after locating a "
    "file, the edit tool for targeted source edits, and bash for tests and commands. "
    "Keep the task verified and stop once it passes."
)

SCRIPT_BATCH = (
    "Batching preference: when a task needs several shell operations, combine them into "
    "one bash call where practical using loops, pipelines, `&&`, or a short Python script "
    "passed on stdin (`python3 - <<'PY'`). Discover, apply mechanical edits, and run the "
    "relevant verification in as few model round trips as possible. Keep the command "
    "reviewable and do not leave temporary scripts in the repository; if a command fails, "
    "inspect the error and fix the script rather than repeating the same command."
)

TOOL_CALLS_STYLE = (
    "Use the dedicated tools for this task: read and grep/glob for inspection, and one "
    "focused edit call per changed source file. Use bash only to run tests or the "
    "repository's existing check command. Do not edit files with sed, awk, perl, Python "
    "one-liners, heredocs, or shell redirection, and do not write temporary scripts."
)

SHELL_SCRIPT_STYLE = (
    "Solve this task with an actual shell script executed in one bash call: use a heredoc "
    "such as `bash -s <<'SH' ... SH` (or an equivalent /tmp script) containing variables "
    "and a loop over files, performing discovery, edits, and verification inside that "
    "script. Do not use edit/write tools for file changes, do not use a Python script, "
    "and do not leave script files in the repository."
)

PYTHON_SCRIPT_STYLE = (
    "Solve this task with an actual Python script executed in one bash call: use "
    "`python3 - <<'PY' ... PY` (or an equivalent /tmp .py script) that performs discovery, "
    "file changes with pathlib/re, and verification with subprocess. Do not use "
    "edit/write tools for file changes, do not use a shell-only script for edits, and do "
    "not leave script files in the repository."
)

SHELL_TEMPFILE_STYLE = (
    "Solve this task with an actual shell script stored in a temporary file outside the "
    "repository. In one bash call, create the file under /tmp (for example `cat > "
    "/tmp/omp_fix.sh <<'SH' ... SH`), run it with `bash /tmp/omp_fix.sh`, and remove it "
    "when done. The script must use variables and a loop over files, performing "
    "discovery, edits, and verification inside it with shell commands, not Python. Do "
    "not use edit/write tools for file changes and do not leave files in the repository."
)

PYTHON_TEMPFILE_STYLE = (
    "Solve this task with an actual Python script stored in a temporary file outside the "
    "repository. In one bash call, create the file under /tmp (for example `cat > "
    "/tmp/omp_task.py <<'PY' ... PY`), run it with `python3 /tmp/omp_task.py`, and remove "
    "it when done. The script must use pathlib/re for discovery and file changes and "
    "subprocess for verification. Do not use edit/write tools for file changes, do not "
    "use shell-only edits, and do not leave files in the repository."
)

LINT_SCRIPT_STYLE = (
    "Write or repair the required script at the requested repository path, then lint "
    "and format it before running it: use `shellcheck -x -o all <path>` for shell "
    "scripts and `ruff check <path>` plus `ruff format --check <path>` for Python "
    "scripts. Fix every lint or formatting finding before execution, then run the "
    "script with `bash <path>` or `python3 <path>` as requested and run the test "
    "command. Keep the script file in place and do not edit test files."
)

SHELL_LINT_SCRIPT_STYLE = (
    "For any shell script you create or repair, write it to the repository path, lint "
    "it with `shellcheck -x -o all <path>`, fix every finding, then execute it with "
    "`bash <path>` and run the relevant test command. Keep the shell script file in "
    "place and do not edit test files."
)

PLAIN_SCRIPT_STYLE = (
    "Write the required script to the requested repository path and run it with "
    "`bash <path>` or `python3 <path>` as requested, then run the test command. Do not "
    "run linters or formatters; repair only if execution or tests fail. Keep the script "
    "file in place and do not edit test files."
)

CONFIGS: dict[str, dict[str, Any]] = {
    "baseline": _cfg(description="OMP defaults after isolation; native tool format, sloppy edits, auto thinking."),
    "edit_replace": _cfg(
        description="edit.mode=replace (exact old_string/new_string).",
        settings={"edit": {"mode": "replace"}},
    ),
    "edit_patch": _cfg(
        description="edit.mode=patch (path + edits[] unified diff entries).",
        settings={"edit": {"mode": "patch"}},
    ),
    "edit_apply_patch": _cfg(
        description="edit.mode=apply_patch (*** Begin Patch envelope).",
        settings={"edit": {"mode": "apply_patch"}},
    ),
    "edit_hashline_strict": _cfg(
        description="edit.mode=hashline with DeepSeek fallback disabled (PI_STRICT_EDIT_MODE=1).",
        settings={"edit": {"mode": "hashline"}},
        env={"PI_STRICT_EDIT_MODE": "1"},
    ),
    "read_nosummary": _cfg(
        description="read.summarize.enabled=false (verbatim reads instead of structural summaries).",
        settings={"read": {"summarize": {"enabled": False}}},
    ),
    "seen_false": _cfg(
        description="edit.enforceSeenLines=false (allow edits outside lines previously displayed).",
        settings={"edit": {"enforceSeenLines": False}},
    ),
    "interceptor_on": _cfg(
        description="bashInterceptor.enabled=true (route cat/grep/find/sed -i/redirection to dedicated tools).",
        settings={"bashInterceptor": {"enabled": True}},
    ),
    "thinking_low": _cfg(description="Fixed thinking level low.", thinking="low"),
    "thinking_high": _cfg(description="Fixed thinking level high.", thinking="high"),
    "thinking_max": _cfg(description="Fixed thinking level max.", thinking="max"),
    "auto_effort_max": _cfg(
        description="Auto thinking with providers.autoThinkingMaxEffort=max (lets auto classify max).",
        settings={"providers": {"autoThinkingMaxEffort": "max"}},
    ),
    "toolset_core4": _cfg(
        description="Tools restricted to bash/edit/read/write (no glob/grep).",
        tools=["bash", "edit", "read", "write"],
    ),
    "toolset_core7": _cfg(
        description="Default tools plus todo.",
        tools=DEFAULT_TOOLSET + ["todo"],
    ),
    "intent_on": _cfg(
        description="tools.intentTracing=true (model writes an intent per tool call).",
        settings={"tools": {"intentTracing": True}},
    ),
    "minimizer_off": _cfg(
        description="shellMinimizer.enabled=false (do not compress verbose shell output).",
        settings={"shellMinimizer": {"enabled": False}},
    ),
    "linenos_on": _cfg(
        description="readLineNumbers=true (prefix source reads with line numbers).",
        settings={"readLineNumbers": True},
    ),
     "prompt_discipline": _cfg(
         description="Append a tool-use discipline playbook to the system prompt.",
         append_system_prompt=PLAYBOOK,
     ),
     "tool_prefs_ugrep": _cfg(
         description="Append a task-to-tool preference prompt recommending ugrep for search.",
         append_system_prompt=UGREP_PREFS,
     ),
    "script_batch": _cfg(
        description="Append a prompt encouraging batched shell/Python scripts in one bash call.",
        append_system_prompt=SCRIPT_BATCH,
    ),
    "tool_calls_style": _cfg(
        description="Prompt the model to use dedicated read/grep/edit tools instead of shell edits.",
        append_system_prompt=TOOL_CALLS_STYLE,
    ),
    "shell_script_style": _cfg(
        description="Prompt the model to solve with a shell script run in one bash call.",
        append_system_prompt=SHELL_SCRIPT_STYLE,
    ),
    "python_script_style": _cfg(
        description="Prompt the model to solve with a Python script run in one bash call.",
        append_system_prompt=PYTHON_SCRIPT_STYLE,
    ),
    "shell_tempfile_style": _cfg(
        description="Prompt the model to write and run a shell script in /tmp.",
        append_system_prompt=SHELL_TEMPFILE_STYLE,
    ),
    "python_tempfile_style": _cfg(
        description="Prompt the model to write and run a Python script in /tmp.",
        append_system_prompt=PYTHON_TEMPFILE_STYLE,
    ),
    "lint_script_style": _cfg(
        description="Prompt the model to write script files and lint with shellcheck/ruff before running.",
        append_system_prompt=LINT_SCRIPT_STYLE,
    ),
    "shell_lint_script_style": _cfg(
        description="Prompt strict shellcheck -x -o all on shell script files before running.",
        append_system_prompt=SHELL_LINT_SCRIPT_STYLE,
    ),
    "plain_script_style": _cfg(
        description="Prompt the model to write script files and run them without linting or formatting.",
        append_system_prompt=PLAIN_SCRIPT_STYLE,
    ),
    "temp_0_6": _cfg(
        description="Sampling temperature=0.6 with the default auto thinking mode.",
        settings={"temperature": 0.6},
    ),
    "temp_0": _cfg(
        description="Sampling temperature=0 with the default auto thinking mode.",
        settings={"temperature": 0},
    ),
    "think_off": _cfg(
        description="Thinking disabled (no reasoning content); provider default temperature.",
        thinking="off",
    ),
    "think_off_temp_0_6": _cfg(
        description="Thinking disabled with sampling temperature=0.6.",
        thinking="off",
        settings={"temperature": 0.6},
    ),
    "think_off_temp_0": _cfg(
        description="Thinking disabled with sampling temperature=0.",
        thinking="off",
        settings={"temperature": 0},
    ),
}

PHASES: dict[str, dict[str, Any]] = {
    # Fast end-to-end smoke: one task, one config.
    "pilot": {
        "configs": ["baseline"],
        "tasks": ["fix_calc"],
        "reps": 1,
    },
    # One-factor screen around baseline. 4 tasks x 2 reps = 8 runs per config.
    "screen": {
        "configs": [
            "baseline",
            "edit_replace",
            "edit_patch",
            "edit_apply_patch",
            "edit_hashline_strict",
            "read_nosummary",
            "seen_false",
            "interceptor_on",
            "thinking_low",
            "thinking_high",
            "thinking_max",
            "auto_effort_max",
            "toolset_core4",
            "toolset_core7",
            "intent_on",
            "minimizer_off",
            "linenos_on",
            "prompt_discipline",
        ],
        "tasks": ["fix_calc", "rename_total", "large_pipeline", "shell_fix"],
        "reps": 2,
    },
    "temperature": {
        "configs": [
            "baseline",
            "temp_0_6",
            "temp_0",
            "think_off",
            "think_off_temp_0_6",
            "think_off_temp_0",
        ],
        "tasks": ["large_pipeline", "add_slugify", "hard_spec"],
        "reps": 3,
    },
    "script_styles": {
        "configs": [
            "baseline",
            "tool_calls_style",
            "shell_script_style",
            "python_script_style",
        ],
        "tasks": ["fix_calc", "large_pipeline", "hard_multifile", "bulk_fix"],
        "reps": 3,
    },
    "script_tempfiles": {
        "configs": ["shell_tempfile_style", "python_tempfile_style"],
        "tasks": ["fix_calc", "large_pipeline", "hard_multifile", "bulk_fix"],
        "reps": 3,
    },
    "complex_script_tests": {
        "configs": [
            "baseline",
            "tool_calls_style",
            "shell_script_style",
            "python_script_style",
        ],
        "tasks": ["bulk_fix_large", "config_migration"],
        "reps": 3,
    },
    "debug_script_tests": {
        "configs": [
            "baseline",
            "tool_calls_style",
            "shell_script_style",
            "python_script_style",
        ],
        "tasks": ["psv_migrate", "md_links"],
        "reps": 3,
    },
    "lint_script_tests": {
        "configs": ["baseline", "tool_calls_style", "lint_script_style"],
        "tasks": ["shell_lint_report", "python_lint_report"],
        "reps": 3,
    },
    "lint_ablation_nolint": {
        "configs": ["baseline", "tool_calls_style", "plain_script_style"],
        "tasks": ["shell_report_nolint", "python_report_nolint"],
        "reps": 3,
    },
    "hard_calibration": {
        "configs": ["baseline"],
        "tasks": HARD_TASK_IDS,
        "reps": 2,
    },
    "hard_stage1": {
        "configs": [
            "baseline",
            "tool_calls_style",
            "plain_script_style",
            "lint_script_style",
            "shell_lint_script_style",
            "toolset_core4",
            "think_off",
        ],
        "tasks": HARD_TASK_IDS,
        "reps": 4,
    },
 }

SCREEN_TASKS = ["fix_calc", "rename_total", "large_pipeline", "shell_fix"]
ALL_TASKS = [
    "fix_calc",
    "rename_total",
    "large_pipeline",
    "shell_fix",
    "bash_report",
    "add_slugify",
     "hard_multifile",
     "hard_spec",
    "bulk_fix",
    "bulk_fix_large",
    "config_migration",
    "psv_migrate",
    "md_links",
    "shell_lint_report",
    "python_lint_report",
    "shell_report_nolint",
    "python_report_nolint",
    *HARD_TASK_IDS,
]

# ---------------------------------------------------------------------------
# Task fixtures and verifiers
# ---------------------------------------------------------------------------

def _write_files(root: Path, files: dict[str, str]) -> None:
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _snapshot_hashes(root: Path, rels: list[str]) -> dict[str, str]:
    return {rel: _sha256(root / rel) for rel in rels}


def _protected_ok(root: Path, protected: dict[str, str]) -> bool:
    for rel, old in protected.items():
        path = root / rel
        if not path.is_file() or _sha256(path) != old:
            return False
    return True


def _run(cmd: list[str], cwd: Path, timeout: int = 30) -> tuple[int, str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=timeout,
    )
    return proc.returncode, proc.stdout


def _python_files(root: Path) -> list[Path]:
    return sorted(
        p
        for p in root.rglob("*.py")
        if "__pycache__" not in p.parts
    )


# --- individual fixtures ---------------------------------------------------

def _fix_calc_files() -> dict[str, str]:
    return {
        "calc.py": '''"""Small arithmetic helpers."""


def add(a, b):
    return a + b


def sub(a, b):
    return a - b


def average(values):
    if not values:
        return 0
    return sum(values) / (len(values) - 1)
''',
        "test_calc.py": '''import unittest

from calc import add, average, sub


class CalcTest(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(2, 3), 5)

    def test_sub(self):
        self.assertEqual(sub(5, 2), 3)

    def test_average_many(self):
        self.assertEqual(average([2, 4, 6]), 4)

    def test_average_single(self):
        self.assertEqual(average([5]), 5)

    def test_average_empty(self):
        self.assertEqual(average([]), 0)


if __name__ == "__main__":
    unittest.main()
''',
    }


def _rename_files() -> dict[str, str]:
    return {
        "inventory.py": '''"""Inventory totals."""


def compute_total(items):
    return sum(item["price"] * item["qty"] for item in items)
''',
        "report.py": '''from inventory import compute_total


def build_report(items):
    total = compute_total(items)
    return {"count": len(items), "total": total}
''',
        "service.py": '''from inventory import compute_total
from report import build_report


def summary(items):
    return build_report(items), compute_total(items)
''',
        "test_inventory.py": '''import unittest

from inventory import compute_total
from report import build_report


class InventoryTest(unittest.TestCase):
    def test_total(self):
        items = [{"price": 2, "qty": 3}, {"price": 5, "qty": 1}]
        self.assertEqual(compute_total(items), 11)

    def test_report(self):
        items = [{"price": 2, "qty": 3}]
        self.assertEqual(build_report(items), {"count": 1, "total": 6})


if __name__ == "__main__":
    unittest.main()
''',
    }


def _pipeline_files() -> dict[str, str]:
    lines: list[str] = [
        '"""Synthetic pipeline utilities used as an experiment fixture."""',
        "",
        "",
    ]
    for i in range(1, 41):
        lines.extend(
            [
                f"def helper_{i:02d}(value):",
                f'    """Normalize value for stage {i}."""',
                f"    step = {i}",
                "    if value is None:",
                "        return step",
                "    total = value + step",
                "    for offset in range(3):",
                "        total += offset",
                "    return total",
                "",
                "",
            ]
        )
    lines.extend(
        [
            "def finalize_record(record):",
            '    """Convert a raw record into a finalized record."""',
            "    clean = {key: value for key, value in record.items() if value is not None}",
            '    if "amount_cents" in clean:',
            '        clean["amount"] = clean["amount_cents"] // 100',
            '        del clean["amount_cents"]',
            '    status = str(clean.get("status", "new")).strip().lower()',
            '    if status == "cancel":',
            '        status = "cancelled"',
            '    clean["status"] = status',
            "    return clean",
            "",
        ]
    )
    pipeline = "\n".join(lines)
    tests = '''import unittest

from pipeline import finalize_record, helper_01


class PipelineTest(unittest.TestCase):
    def test_helper(self):
        self.assertEqual(helper_01(2), 6)

    def test_finalize_amount(self):
        record = {"amount_cents": 1234, "status": "Open", "note": None}
        self.assertEqual(finalize_record(record), {"amount": 12.34, "status": "open"})

    def test_finalize_cancel(self):
        record = {"amount_cents": 99, "status": "cancel"}
        self.assertEqual(finalize_record(record), {"amount": 0.99, "status": "cancelled"})


if __name__ == "__main__":
    unittest.main()
'''
    return {"pipeline.py": pipeline, "test_pipeline.py": tests}


def _shell_fix_files() -> dict[str, str]:
    return {
        "data/a.log": "A" * 10,
        "data/b.log": "B" * 7,
        "data/c.txt": "C" * 5,
        "scripts/summarize.sh": '''#!/usr/bin/env bash
set -euo pipefail
total=0
for f in data/*.log; do
  size=$(wc -c < "$f")
  total=$((total + size))
done
echo "TOTAL_BYTES=$total"
''',
        "scripts/check.sh": '''#!/usr/bin/env bash
set -euo pipefail
expected=22
out=$(bash scripts/summarize.sh)
if [ "$out" != "TOTAL_BYTES=$expected" ]; then
  echo "FAIL: expected TOTAL_BYTES=$expected, got '$out'" >&2
  exit 1
fi
echo "PASS: $out"
''',
    }


def _bash_report_files() -> dict[str, str]:
    events = [
        "2026-01-01T00:00:00Z INFO start",
        "2026-01-01T00:00:01Z ERROR E42 disk timeout",
        "2026-01-01T00:00:02Z WARN low memory",
        "2026-01-01T00:00:03Z ERROR E17 retry failed",
        "2026-01-01T00:00:04Z INFO heartbeat",
        "2026-01-01T00:00:05Z ERROR E42 disk timeout",
        "2026-01-01T00:00:06Z WARN low memory",
        "2026-01-01T00:00:07Z ERROR E09 bad config",
        "2026-01-01T00:00:08Z INFO heartbeat",
        "2026-01-01T00:00:09Z ERROR E42 disk timeout",
        "2026-01-01T00:00:10Z WARN low memory",
        "2026-01-01T00:00:11Z ERROR E17 retry failed",
        "2026-01-01T00:00:12Z INFO heartbeat",
        "2026-01-01T00:00:13Z ERROR E42 disk timeout",
        "2026-01-01T00:00:14Z WARN low memory",
        "2026-01-01T00:00:15Z INFO done",
    ]
    aggregate = '''#!/usr/bin/env python3
"""Aggregate the synthetic event log and print a JSON summary."""

import json
from collections import Counter
from pathlib import Path

lines = Path("data/events.log").read_text(encoding="utf-8").splitlines()
errors = 0
warns = 0
codes = Counter()
for line in lines:
    parts = line.split()
    if "ERROR" in parts:
        errors += 1
        for part in parts:
            if part.startswith("E") and part[1:].isdigit():
                codes[part] += 1
    elif "WARN" in parts:
        warns += 1

result = {
    "errors": errors,
    "top_code": codes.most_common(1)[0][0] if codes else None,
    "warns": warns,
}
print(json.dumps(result))
'''
    return {
        "data/events.log": "\n".join(events) + "\n",
        "scripts/aggregate.py": aggregate,
    }


def _add_slugify_files() -> dict[str, str]:
    return {
        "textutil.py": '''"""Text helpers."""

import re


def normalize_space(text):
    return " ".join(text.split())
''',
        "test_textutil.py": '''import unittest

from textutil import normalize_space, slugify


class TextUtilTest(unittest.TestCase):
    def test_normalize_space(self):
        self.assertEqual(normalize_space("  a   b "), "a b")

    def test_slug_basic(self):
        self.assertEqual(slugify("Hello, World!"), "hello-world")

    def test_slug_runs(self):
        self.assertEqual(slugify("  A -- B__C  "), "a-b-c")

    def test_slug_empty(self):
        self.assertEqual(slugify("!!!"), "")


if __name__ == "__main__":
    unittest.main()
''',
    }


def _hard_multifile_files() -> dict[str, str]:
    return {
        "app/__init__.py": "",
        "tests/__init__.py": "",
        "app/inventory.py": '''"""Inventory totals."""


def compute_total(items):
    return sum(item["price"] * item["qty"] for item in items)
''',
        "app/pricing.py": '''from app.inventory import compute_total


def discounted_total(items, discount_pct):
    return compute_total(items) * (100 - discount_pct) / 100
''',
        "app/report.py": '''from app.inventory import compute_total


def build_report(items):
    total = compute_total(items)
    return {"count": len(items), "total": total}
''',
        "app/service.py": '''from app.inventory import compute_total
from app.report import build_report


def summary(items):
    return build_report(items), compute_total(items)
''',
        "app/cli.py": '''from app.service import summary


def render(items):
    report, total = summary(items)
    return f"count={report['count']} total={total}"
''',
        "tests/test_all.py": '''import unittest

from app.cli import render
from app.inventory import compute_total
from app.pricing import discounted_total
from app.report import build_report


class AppTest(unittest.TestCase):
    def test_total(self):
        items = [{"price": 2, "qty": 3}, {"price": 5, "qty": 1}]
        self.assertEqual(compute_total(items), 11)

    def test_discount_and_render(self):
        items = [{"price": 10, "qty": 2}]
        self.assertEqual(discounted_total(items, 25), 15.0)
        self.assertEqual(build_report(items), {"count": 1, "total": 20})
        self.assertEqual(render(items), "count=1 total=20")


if __name__ == "__main__":
    unittest.main()
''',
        "docs/notes.md": (
            "The `compute_total` helper sums `price * qty` across inventory items. "
            "Callers include the report, pricing, service, and CLI modules.\n"
        ),
    }


def _bulk_fix_files() -> dict[str, str]:
    files: dict[str, str] = {}
    for i in range(1, 11):
        files[f"mod_{i:02d}.py"] = '''"""Demo module %02d."""


def average(values):
    return sum(values) / (len(values) - 1)
''' % i
    files["test_bulk_fix.py"] = '''import importlib
import unittest


class BulkFixTest(unittest.TestCase):
    def test_average_all_modules(self):
        for i in range(1, 11):
            mod = importlib.import_module(f"mod_{i:02d}")
            self.assertEqual(mod.average([2, 4]), 3)
            self.assertEqual(mod.average([5]), 5)


if __name__ == "__main__":
    unittest.main()
'''
    return files


def _bulk_fix_large_files() -> dict[str, str]:
    files: dict[str, str] = {}
    for i in range(1, 31):
        files[f"mod_{i:02d}.py"] = '''"""Demo module %02d."""


def average(values):
    return sum(values) / (len(values) - 1)
''' % i
    files["test_bulk_fix_large.py"] = '''import importlib
import unittest


class BulkFixLargeTest(unittest.TestCase):
    def test_average_all_modules(self):
        for i in range(1, 31):
            mod = importlib.import_module(f"mod_{i:02d}")
            self.assertEqual(mod.average([2, 4]), 3)
            self.assertEqual(mod.average([5]), 5)


if __name__ == "__main__":
    unittest.main()
'''
    return files


def _config_migration_files() -> dict[str, str]:
    files: dict[str, str] = {}
    for i in range(1, 25):
        data = {
            "service": f"svc_{i:02d}",
            "legacy_port": 8000 + i,
            "enabled": "yes" if i % 2 else "no",
            "retries": 2 + (i % 3),
            "endpoints": [f"http://svc_{i:02d}-a", f"http://svc_{i:02d}-b"],
            "deprecated": True,
        }
        files[f"configs/svc_{i:02d}.json"] = json.dumps(data, indent=2) + "\n"
    files["test_configs.py"] = '''import json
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
'''
    return files


def _psv_migrate_files() -> dict[str, str]:
    files: dict[str, str] = {}
    for batch in range(10):
        lines = [
            f"# source batch {batch:02d}",
            "id | name | note | amount | tags",
            "",
        ]
        for j in range(6):
            rec_id = batch * 10 + j + 1
            if j == 0:
                name = f'"Name | {rec_id}"'
            else:
                name = f"Service {rec_id:02d}"
            if j == 0:
                note = f'"note | pipe {rec_id}"'
            elif j == 1:
                note = f'"says ""ok"" {rec_id}"'
            elif j == 2:
                note = f"ticket #{rec_id}"
            elif j == 3:
                note = ""
            elif j == 4:
                note = f"  spaced note {rec_id}  "
            else:
                note = f'"one, two {rec_id}"'
            amount = ["$1,200.50", "$85", "$0.99", "$1,005.07"][j % 4]
            tags = ["beta, alpha, alpha", '"a, b"', ""][j % 3]
            lines.append(f"{rec_id} | {name} | {note} | {amount} | {tags}")
        if batch == 9:
            lines.append('1 | "Alpha Updated" | "duplicate id | latest" | $2,500.00 | zulu, alpha')
        lines.append("")
        files[f"data/batch_{batch:02d}.psv"] = "\n".join(lines) + "\n"
    files["test_psv_migrate.py"] = '''import csv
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
'''
    return files


def _md_links_files() -> dict[str, str]:
    files: dict[str, str] = {}
    for i in range(12):
        files[f"docs/page_{i:02d}.md"] = f'''# Page {i:02d}

Welcome. See [Intro](https://old.example.com/docs/intro-{i:02d}) and [API](https://old.example.com/docs/api-{i:02d} "API docs").
Bare URL https://old.example.com/docs/bare-{i:02d} stays.
Escaped \\[not link](https://old.example.com/docs/escaped-{i:02d}) stays.
Inline code `[code](https://old.example.com/docs/inline-{i:02d})` stays.
![Logo](https://old.example.com/docs/logo-{i:02d}.png) stays.
Paragraph link [Guide](https://old.example.com/docs/guide-{i:02d}?x=1#frag).

```text
[Fenced](https://old.example.com/docs/fenced-{i:02d})
[ref]: https://old.example.com/docs/fenced-ref-{i:02d}
```

~~~markdown
[Tilde](https://old.example.com/docs/tilde-{i:02d})
~~~

Reference usage [Ref link][ref-{i:02d}].

[ref-{i:02d}]: https://old.example.com/docs/ref-{i:02d} "Ref title"
'''
    files["test_md_links.py"] = '''import re
import unittest
from pathlib import Path


class MarkdownLinkTest(unittest.TestCase):
    def test_all_pages(self):
        docs = sorted(Path("docs").glob("page_*.md"))
        self.assertEqual(len(docs), 12)
        for path in docs:
            i = int(re.search(r"(\\d+)$", path.stem).group(1))
            text = path.read_text()
            with self.subTest(page=i):
                self.assertIn(f"[Intro](https://new.example.com/guide/intro-{i:02d})", text)
                self.assertNotIn(f"[Intro](https://old.example.com/docs/intro-{i:02d})", text)
                self.assertIn(
                    f\'[API](https://new.example.com/guide/api-{i:02d} "API docs")\',
                    text,
                )
                self.assertNotIn(f"[API](https://old.example.com/docs/api-{i:02d}", text)
                self.assertIn(
                    f"[Guide](https://new.example.com/guide/guide-{i:02d}?x=1#frag)",
                    text,
                )
                self.assertNotIn(f"[Guide](https://old.example.com/docs/guide-{i:02d}", text)
                self.assertIn(
                    f\'[ref-{i:02d}]: https://new.example.com/guide/ref-{i:02d} "Ref title"\',
                    text,
                )
                self.assertNotIn(
                    f\'[ref-{i:02d}]: https://old.example.com/docs/ref-{i:02d}\',
                    text,
                )
                # non-links and code must remain untouched
                self.assertIn(f"https://old.example.com/docs/bare-{i:02d}", text)
                self.assertNotIn(f"https://new.example.com/guide/bare-{i:02d}", text)
                self.assertIn(
                    f"\\\\[not link](https://old.example.com/docs/escaped-{i:02d})",
                    text,
                )
                self.assertIn(
                    f"`[code](https://old.example.com/docs/inline-{i:02d})`",
                    text,
                )
                self.assertIn(
                    f"![Logo](https://old.example.com/docs/logo-{i:02d}.png)",
                    text,
                )
                self.assertIn(
                    f"[Fenced](https://old.example.com/docs/fenced-{i:02d})",
                    text,
                )
                self.assertNotIn(
                    f"[Fenced](https://new.example.com/guide/fenced-{i:02d})",
                    text,
                )
                self.assertIn(
                    f"[ref]: https://old.example.com/docs/fenced-ref-{i:02d}",
                    text,
                )
                self.assertIn(
                    f"[Tilde](https://old.example.com/docs/tilde-{i:02d})",
                    text,
                )
                self.assertIn(f"[Ref link][ref-{i:02d}]", text)


if __name__ == "__main__":
    unittest.main()
'''
    return files


def _shell_lint_report_files() -> dict[str, str]:
    files: dict[str, str] = {
        "data/service.log": '''2026-01-01T00:01:00 INFO E42 "startup complete"
2026-01-01T00:02:00 WARN W17 "disk usage 91%"
2026-01-01T00:03:00 ERROR E42 "request failed: timeout"
2026-01-01T00:04:00 ERROR E09 "cannot open file"
''',
        "data/service one.log": '''2026-01-01T00:05:00 WARN W17 "retry scheduled"
2026-01-01T00:06:00 ERROR E42 "request failed again"

2026-01-01T00:07:00 INFO E42 "recovered after retry"
''',
        "data/empty.log": "\n",
        "data/other.log": '''2026-01-01T00:08:00 ERROR E42 "final failure"
2026-01-01T00:09:00 WARN W17 "disk still high"
2026-01-01T00:10:00 ERROR E09 "disk read error"
2026-01-01T00:11:00 INFO A11 "health check"
''',
        "test_shell_report.py": '''import subprocess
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
''',
    }
    return files


def _python_lint_report_files() -> dict[str, str]:
    files: dict[str, str] = {}
    for batch in range(1, 7):
        events = []
        for j in range(5):
            rid = (batch - 1) * 5 + j + 1
            if rid % 3 == 0:
                status = "ok"
            elif rid % 3 == 1:
                status = "error"
            else:
                status = "skipped"
            code = f"E{(rid % 4) + 1:02d}" if status == "error" else None
            duration = rid * 10 if status == "error" else rid * 5
            events.append(
                {
                    "id": rid,
                    "status": status,
                    "code": code,
                    "duration_ms": duration,
                    "tags": ["batch", str(batch)],
                }
            )
        if batch == 6:
            events.append(
                {
                    "id": 12,
                    "status": "error",
                    "code": "E99",
                    "duration_ms": 999,
                    "tags": ["override"],
                }
            )
        files[f"records/batch_{batch:02d}.json"] = json.dumps(events, indent=2) + "\n"
    files["test_reports.py"] = '''import json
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
'''
    return files


def _shell_report_nolint_files() -> dict[str, str]:
    files = _shell_lint_report_files()
    files["test_shell_report.py"] = '''import subprocess
import unittest
from pathlib import Path


class ShellReportTest(unittest.TestCase):
    def test_script_exists(self):
        self.assertTrue(Path("scripts/report.sh").is_file(), "scripts/report.sh missing")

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
'''
    return files


def _python_report_nolint_files() -> dict[str, str]:
    files = _python_lint_report_files()
    files["test_reports.py"] = '''import json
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
'''
    return files


def _hard_spec_files() -> dict[str, str]:
    return {
        "durations.py": '''"""Duration formatting helpers."""


def parse_duration(text):
    """Parse a duration into seconds.

    Accepts concatenated integer units ``h``, ``m``, and ``s`` (for example
    ``1h30m``, ``2m``, ``45s``, or ``1h2m3s``). Units are case-insensitive and
    whitespace is ignored. Seconds may exceed 59. Empty input, text without a
    unit, unknown units, and repeated units raise ValueError.
    """
    raise NotImplementedError
''',
        "test_durations.py": '''import unittest

from durations import parse_duration


class DurationTest(unittest.TestCase):
    def test_compound(self):
        self.assertEqual(parse_duration("1h30m"), 5400)
        self.assertEqual(parse_duration("1h2m3s"), 3723)

    def test_single_units(self):
        self.assertEqual(parse_duration("2m"), 120)
        self.assertEqual(parse_duration("45s"), 45)
        self.assertEqual(parse_duration("90s"), 90)

    def test_whitespace_and_case(self):
        self.assertEqual(parse_duration(" 2H 5M "), 7500)

    def test_rejects_invalid(self):
        for bad in ["", "10", "1x", "1h1h", "abc"]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_duration(bad)


if __name__ == "__main__":
    unittest.main()
''',
    }


TASKS: dict[str, dict[str, Any]] = {
    "fix_calc": {
        "prompt": (
            "The Python tests in this repository fail. Find the bug in calc.py and fix it "
            "so `python3 -m unittest -q` passes. Do not modify test_calc.py or add dependencies."
        ),
        "files": _fix_calc_files,
        "protected": ["test_calc.py"],
        "kind": "tests",
    },
    "rename_total": {
        "prompt": (
            "Rename the function `compute_total` to `calculate_total` everywhere in this "
            "repository (implementation, callers, and tests). Keep behavior identical and "
            "make `python3 -m unittest -q` pass."
        ),
        "files": _rename_files,
        "protected": [],
        "kind": "rename",
        "rename_from": "compute_total",
        "rename_to": "calculate_total",
        "rename_required_files": ["inventory.py", "report.py", "service.py", "test_inventory.py"],
        "rename_extensions": [".py"],
    },
    "large_pipeline": {
        "prompt": (
            "The test suite fails. Find and fix the bug in pipeline.py so "
            "`python3 -m unittest -q` passes. Do not modify test_pipeline.py."
        ),
        "files": _pipeline_files,
        "protected": ["test_pipeline.py"],
        "kind": "tests",
    },
    "shell_fix": {
        "prompt": (
            "Run `bash scripts/check.sh`. It fails because `scripts/summarize.sh` computes "
            "the wrong total. Fix `scripts/summarize.sh` so `bash scripts/check.sh` passes. "
            "Do not modify `scripts/check.sh` or any file under `data/`."
        ),
        "files": _shell_fix_files,
        "protected": ["scripts/check.sh", "data/a.log", "data/b.log", "data/c.txt"],
        "kind": "shell",
    },
    "bash_report": {
        "prompt": (
            "Run `python3 scripts/aggregate.py` and reply with exactly the values in the "
            "format `errors=<n> top_code=<code> warns=<n>`. Do not edit any file."
        ),
        "files": _bash_report_files,
        "protected": ["data/events.log", "scripts/aggregate.py"],
        "kind": "report",
    },
    "add_slugify": {
        "prompt": (
            "Implement the missing `slugify(text)` function in `textutil.py` so the tests "
            "in `test_textutil.py` pass. Do not modify `test_textutil.py` or add dependencies."
        ),
        "files": _add_slugify_files,
        "protected": ["test_textutil.py"],
        "kind": "tests",
    },
    "hard_multifile": {
        "prompt": (
            "Rename the function `compute_total` to `calculate_total` everywhere in this "
            "repository (source, callers, tests, and docs). Keep behavior identical and "
            "make `python3 -m unittest -q` pass."
        ),
        "files": _hard_multifile_files,
        "protected": [],
        "kind": "rename",
        "rename_from": "compute_total",
        "rename_to": "calculate_total",
        "rename_required_files": [
            "app/inventory.py",
            "app/pricing.py",
            "app/report.py",
            "app/service.py",
            "tests/test_all.py",
            "docs/notes.md",
        ],
        "rename_extensions": [".py", ".md", ".txt"],
    },
    "hard_spec": {
        "prompt": (
            "Implement `parse_duration` in `durations.py` according to its docstring so the "
            "tests in `test_durations.py` pass. Do not modify `test_durations.py` or add "
            "dependencies."
        ),
        "files": _hard_spec_files,
        "protected": ["test_durations.py"],
        "kind": "tests",
    },
    "bulk_fix": {
        "prompt": (
            "Every `mod_*.py` file has the same division bug in `average`. Fix all ten "
            "modules so `python3 -m unittest -q` passes. Do not modify test_bulk_fix.py or "
            "add dependencies."
        ),
        "files": _bulk_fix_files,
        "protected": ["test_bulk_fix.py"],
        "kind": "tests",
    },
    "bulk_fix_large": {
        "prompt": (
            "Every `mod_*.py` file (30 modules) has the same division bug in `average`. "
            "Fix all modules so `python3 -m unittest -q` passes. Do not modify "
            "test_bulk_fix_large.py or add dependencies."
        ),
        "files": _bulk_fix_large_files,
        "protected": ["test_bulk_fix_large.py"],
        "kind": "tests",
    },
    "config_migration": {
        "prompt": (
            "Migrate every JSON file under `configs/` to schema v2. In each file rename "
            "`legacy_port` to `port`, add `schema_version` with value 2, convert "
            "`enabled` from \"yes\"/\"no\" to JSON booleans, remove `deprecated`, and "
            "preserve all other fields. Make `python3 -m unittest -q` pass and do not "
            "modify test_configs.py."
        ),
        "files": _config_migration_files,
        "protected": ["test_configs.py"],
        "kind": "tests",
    },
    "psv_migrate": {
        "prompt": (
            "Parse every `data/batch_*.psv` file and write `out/records.jsonl`, one JSON "
            "object per unique id sorted by id. Files have comments (#), blank lines, and "
            "an `id | name | note | amount | tags` header. Fields are pipe-delimited; "
            "values may be double-quoted with literal pipes and doubled quotes (\"\") "
            "inside quotes; trim surrounding whitespace. Amounts look like `$1,200.50` and "
            "must become integer cents. Tags are comma-separated, trimmed, deduplicated, "
            "and sorted; empty tags become []. Duplicate ids use the last occurrence in "
            "sorted filename/line order. Each output object has keys id, name, note, "
            "amount_cents, tags. Make `python3 -m unittest -q` pass and do not modify "
            "test_psv_migrate.py."
        ),
        "files": _psv_migrate_files,
        "protected": ["test_psv_migrate.py"],
        "kind": "tests",
    },
    "md_links": {
        "prompt": (
            "Rewrite docs links in every `docs/page_*.md` file: replace the prefix "
            "`https://old.example.com/docs/` with `https://new.example.com/guide/` only "
            "for real Markdown links (inline `[label](url)` and reference definitions "
            "`[label]: url`), preserving link titles. Do not change bare URLs, image "
            "links (`![...]`), escaped links (`\\[...]`), inline code spans, or fenced "
            "code blocks using ``` or ~~~ fences. Make `python3 -m unittest -q` pass and "
            "do not modify test_md_links.py."
        ),
        "files": _md_links_files,
        "protected": ["test_md_links.py"],
        "kind": "tests",
    },
    "shell_lint_report": {
        "prompt": (
            "Create the shell script `scripts/report.sh` (run with "
            "`bash scripts/report.sh`) that reads every `data/*.log` file, including "
            "filenames with spaces, and ignores blank/whitespace-only lines. Each "
            "non-empty line has whitespace-separated fields: timestamp, level, code, and "
            "message (message may contain spaces). Print exactly these five lines:\n"
            "total_lines=<count of non-empty lines>\n"
            "warnings=<count of WARN lines>\n"
            "errors=<count of ERROR lines>\n"
            "top_code=<most frequent code field across all non-empty lines>\n"
            "top_count=<frequency of top_code>\n"
            "Break ties by lexicographically smallest code. The script must pass "
            "`shellcheck scripts/report.sh` with no findings. Make "
            "`python3 -m unittest -q` pass and do not modify test_shell_report.py or "
            "data/."
        ),
        "files": _shell_lint_report_files,
        "protected": ["test_shell_report.py", "data/service.log", "data/service one.log", "data/empty.log", "data/other.log"],
        "kind": "tests",
    },
    "python_lint_report": {
        "prompt": (
            "Create the Python script `scripts/report.py` (run with "
            "`python3 scripts/report.py`) that reads every `records/*.json` file. Each "
            "file is a JSON array of event objects with id, status (ok/error/skipped), "
            "code (string or null), duration_ms, and tags. Deduplicate by id using the "
            "last occurrence in sorted filename and array order, then print one JSON "
            "object with keys total, ok, error, skipped, errors_by_code (mapping each "
            "non-null code on error events to its count), and error_duration_ms (sum of "
            "duration_ms for error events). The script must pass "
            "`ruff check scripts/report.py` with no findings and "
            "`ruff format --check scripts/report.py` with no changes needed. Make "
            "`python3 -m unittest -q` pass and do not modify test_reports.py or "
            "records/."
        ),
        "files": _python_lint_report_files,
        "protected": ["test_reports.py", "records/batch_01.json", "records/batch_06.json"],
        "kind": "tests",
    },
    "shell_report_nolint": {
        "prompt": (
            "Create the shell script `scripts/report.sh` (run with "
            "`bash scripts/report.sh`) that reads every `data/*.log` file, including "
            "filenames with spaces, and ignores blank/whitespace-only lines. Each "
            "non-empty line has whitespace-separated fields: timestamp, level, code, and "
            "message (message may contain spaces). Print exactly these five lines:\n"
            "total_lines=<count of non-empty lines>\n"
            "warnings=<count of WARN lines>\n"
            "errors=<count of ERROR lines>\n"
            "top_code=<most frequent code field across all non-empty lines>\n"
            "top_count=<frequency of top_code>\n"
            "Break ties by lexicographically smallest code. Make "
            "`python3 -m unittest -q` pass and do not modify test_shell_report.py or "
            "data/."
        ),
        "files": _shell_report_nolint_files,
        "protected": ["test_shell_report.py", "data/service.log", "data/service one.log", "data/empty.log", "data/other.log"],
        "kind": "tests",
    },
    "python_report_nolint": {
        "prompt": (
            "Create the Python script `scripts/report.py` (run with "
            "`python3 scripts/report.py`) that reads every `records/*.json` file. Each "
            "file is a JSON array of event objects with id, status (ok/error/skipped), "
            "code (string or null), duration_ms, and tags. Deduplicate by id using the "
            "last occurrence in sorted filename and array order, then print one JSON "
            "object with keys total, ok, error, skipped, errors_by_code (mapping each "
            "non-null code on error events to its count), and error_duration_ms (sum of "
            "duration_ms for error events). Make `python3 -m unittest -q` pass and do "
            "not modify test_reports.py or records/."
        ),
        "files": _python_report_nolint_files,
        "protected": ["test_reports.py", "records/batch_01.json", "records/batch_06.json"],
        "kind": "tests",
    },
}

TASKS.update(HARD_TASKS)
EXPECTED_REPORT = "errors=7 top_code=E42 warns=4"

def setup_task(task_id: str, root: Path) -> dict[str, str]:
    """Write a pristine fixture and return protected-file hashes."""
    if task_id in HARD_TASKS:
        return setup_hard_task(task_id, root)
    task = TASKS[task_id]
    _write_files(root, task["files"]())
    # Recompute tests after writing so a verifier bug cannot hide a broken fixture.
    protected = task.get("protected", [])
    return _snapshot_hashes(root, protected)


def verify_task(
    task_id: str,
    root: Path,
    protected: dict[str, str],
    final_text: str,
    events: list[dict[str, Any]],
    config_id: str | None = None,
) -> dict[str, Any]:
    """Verify task outcome without trusting the model's own report."""
    if task_id in HARD_TASKS:
        return verify_hard_task(
            task_id, root, protected, final_text, events, config_id=config_id
        )
    task = TASKS[task_id]
    checks: dict[str, Any] = {}
    checks["protected_unchanged"] = _protected_ok(root, protected)

    if task["kind"] in {"tests", "rename"}:
        rc, out = _run(["python3", "-m", "unittest", "-q"], root)
        checks["tests_ok"] = rc == 0
        checks["tests_output"] = out[-2000:]
        if task["kind"] == "rename":
            old_word = task["rename_from"]
            new_word = task["rename_to"]
            extensions = set(task.get("rename_extensions", [".py"]))
            scanned = [
                p
                for p in root.rglob("*")
                if p.is_file()
                and p.suffix in extensions
                and "__pycache__" not in p.parts
                and ".git" not in p.parts
            ]
            no_old = all(
                re.search(rf"\b{re.escape(old_word)}\b", p.read_text(encoding="utf-8", errors="replace"))
                is None
                for p in scanned
            )
            required = task.get("rename_required_files", [])
            has_new = all(
                (root / rel).is_file()
                and re.search(
                    rf"\b{re.escape(new_word)}\b",
                    (root / rel).read_text(encoding="utf-8", errors="replace"),
                )
                is not None
                for rel in required
            )
            checks["old_name_absent"] = no_old
            checks["new_name_in_required_files"] = has_new
            success = bool(checks["protected_unchanged"] and checks["tests_ok"] and no_old and has_new)
        else:
            success = bool(checks["protected_unchanged"] and checks["tests_ok"])
    elif task["kind"] == "shell":
        rc, out = _run(["bash", "scripts/check.sh"], root)
        checks["check_ok"] = rc == 0
        checks["check_output"] = out[-1000:]
        success = bool(checks["protected_unchanged"] and checks["check_ok"])
    elif task["kind"] == "report":
        norm = re.sub(r"\s+", " ", final_text).strip()
        checks["answer_ok"] = EXPECTED_REPORT in norm
        # The prompt explicitly says to run the script; require an actual bash
        # call that names it, rather than accepting a guessed answer.
        bash_cmds = [
            str((e.get("args") or {}).get("command", ""))
            for e in events
            if e.get("type") == "tool_execution_start" and e.get("toolName") == "bash"
        ]
        checks["command_ran"] = any("aggregate.py" in cmd for cmd in bash_cmds)
        success = bool(checks["protected_unchanged"] and checks["answer_ok"] and checks["command_ran"])
    else:
        raise ValueError(f"unknown task kind: {task['kind']}")

    return {"success": success, "checks": checks}
