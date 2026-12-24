"""Aggregator for the Stage 0/1 failure-prone hard-task suite."""

from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    from . import hard_tasks_a as _a
    from . import hard_tasks_b as _b
except ImportError:  # Loaded with harness/ on sys.path by run.py.
    import hard_tasks_a as _a  # type: ignore
    import hard_tasks_b as _b  # type: ignore


HARD_TASKS: dict[str, dict[str, Any]] = {**_a.TASKS, **_b.TASKS}
HARD_TASK_IDS = list(HARD_TASKS)


def setup_hard_task(task_id: str, root: Path) -> dict[str, str]:
    module = _a if task_id in _a.TASKS else _b
    return module.setup_task(task_id, root)


def verify_hard_task(
    task_id: str,
    root: Path,
    protected: dict[str, str],
    final_text: str,
    events: list[dict[str, Any]],
    config_id: str | None = None,
) -> dict[str, Any]:
    module = _a if task_id in _a.TASKS else _b
    return module.verify_task(task_id, root, protected, final_text, events, config_id)
