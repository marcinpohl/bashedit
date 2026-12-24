"""Shared helpers for the Stage 0/1 failure-prone hard-task suite.

Kept independent from experiment.py so task modules can be developed and
verified without circular imports.
"""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path
from typing import Any, Iterable


LINT_CONFIGS = {"lint_script_style"}
SHELL_LINT_CONFIGS = {"shell_lint_script_style"}


def write_files(root: Path, files: dict[str, str]) -> None:
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot_hashes(root: Path, rels: Iterable[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for rel in rels:
        path = root / rel
        out[rel] = sha256(path) if path.is_file() else "<missing>"
    return out


def protected_ok(root: Path, protected: dict[str, str]) -> bool:
    for rel, digest in protected.items():
        path = root / rel
        if not path.is_file() or sha256(path) != digest:
            return False
    return True


def run(cmd: list[str], cwd: Path, timeout: int = 30) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return proc.returncode, (proc.stdout + proc.stderr)[-40000:]
    except subprocess.TimeoutExpired as exc:
        out = ""
        if isinstance(exc.stdout, str):
            out += exc.stdout
        if isinstance(exc.stderr, str):
            out += exc.stderr
        return 124, f"timeout: {out}"[-40000:]
    except FileNotFoundError as exc:
        return 127, str(exc)


def discover_scripts(root: Path) -> tuple[list[str], list[str]]:
    scripts = root / "scripts"
    if not scripts.is_dir():
        return [], []
    py: list[str] = []
    sh: list[str] = []
    for path in sorted(scripts.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if path.suffix == ".py":
            py.append(rel)
        elif path.suffix == ".sh":
            sh.append(rel)
    return py, sh


def lint_gate(
    root: Path,
    config_id: str | None,
    required_py: Iterable[str] = (),
    required_sh: Iterable[str] = (),
) -> dict[str, Any]:
    """Apply config-dependent lint/format checks for deliverable scripts.

    Behavior-only arms do not run linters. `lint_script_style` enforces Ruff
    lint+format on Python scripts and strict ShellCheck on shell scripts.
    `shell_lint_script_style` enforces strict ShellCheck on shell scripts.
    """
    enforce_py = config_id in LINT_CONFIGS
    enforce_sh = config_id in LINT_CONFIGS or config_id in SHELL_LINT_CONFIGS
    if not enforce_py and not enforce_sh:
        return {"lint_gated": False, "lint_ok": True, "lint_checks": []}

    discovered_py, discovered_sh = discover_scripts(root)
    py_paths = (set(required_py) | set(discovered_py)) if enforce_py else set()
    sh_paths = (set(required_sh) | set(discovered_sh)) if enforce_sh else set()

    checks: list[dict[str, Any]] = []
    ok = True
    for rel in sorted(py_paths):
        path = root / rel
        if not path.is_file():
            checks.append({"check": "ruff_check", "path": rel, "ok": False, "output": "missing"})
            ok = False
            continue
        rc, out = run(["ruff", "check", rel], root)
        checks.append({"check": "ruff_check", "path": rel, "ok": rc == 0, "output": out[-500:]})
        ok = ok and rc == 0
        rc, out = run(["ruff", "format", "--check", rel], root)
        checks.append({"check": "ruff_format", "path": rel, "ok": rc == 0, "output": out[-500:]})
        ok = ok and rc == 0
    for rel in sorted(sh_paths):
        path = root / rel
        if not path.is_file():
            checks.append({"check": "shellcheck", "path": rel, "ok": False, "output": "missing"})
            ok = False
            continue
        rc, out = run(["shellcheck", "-x", "-o", "all", rel], root)
        checks.append({"check": "shellcheck", "path": rel, "ok": rc == 0, "output": out[-800:]})
        ok = ok and rc == 0
    return {"lint_gated": True, "lint_ok": ok, "lint_checks": checks}
