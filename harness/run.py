#!/usr/bin/env python3
"""Run the OMP + DeepSeek Flash tool-call experiment.

Examples:
    python3 harness/run.py --phase pilot
    python3 harness/run.py --phase screen --out-dir results/screen
    python3 harness/run.py --configs baseline,edit_replace --tasks fix_calc --reps 1
    python3 harness/run.py --phase screen --resume

One run = one fresh fixture copy, one headless `omp --mode json` process, and
one deterministic verifier check.  Results are appended to <out-dir>/runs.jsonl
after every run so an interrupted batch can continue with --resume.
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from experiment import (  # noqa: E402
    ALL_TASKS,
    BASE_FLAGS,
    BASE_SETTINGS,
    CONFIGS,
    MODEL,
    PHASES,
    TASKS,
    setup_task,
    verify_task,
)

# Peak list prices for deepseek/deepseek-flash, USD per million tokens.
# OMP may report off-peak (50%) or cached prices; these normalized numbers let
# configurations be compared independently of wall-clock tariff and cache luck.
PRICE_IN = 0.30
PRICE_CACHE_READ = 0.006
PRICE_OUT = 1.20


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def _yaml_scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, (int, float)):
        return str(value)
    return json.dumps(value)


def dump_yaml(obj: dict[str, Any], indent: int = 0) -> str:
    lines: list[str] = []
    for key, value in obj.items():
        prefix = " " * indent
        if isinstance(value, dict):
            if not value:
                lines.append(f"{prefix}{key}: {{}}")
            else:
                lines.append(f"{prefix}{key}:")
                lines.extend(dump_yaml(value, indent + 2).splitlines())
        elif isinstance(value, list):
            if not value:
                lines.append(f"{prefix}{key}: []")
            else:
                lines.append(f"{prefix}{key}:")
                for item in value:
                    lines.append(f"{prefix}  - {_yaml_scalar(item)}")
        else:
            lines.append(f"{prefix}{key}: {_yaml_scalar(value)}")
    return "\n".join(lines) + "\n"


def clean_env(agent_dir: Path, extra: dict[str, str]) -> dict[str, str]:
    # Start from a small allowlist so ambient PI_*/OMP_* variables and other
    # provider credentials cannot silently change settings or route calls.
    keep = {
        "PATH",
        "HOME",
        "LANG",
        "LC_ALL",
        "TMPDIR",
        "TZ",
        "USER",
        "LOGNAME",
        "SHELL",
        "DEEPSEEK_API_KEY",
    }
    env = {k: v for k, v in os.environ.items() if k in keep}
    env["PI_CODING_AGENT_DIR"] = str(agent_dir)
    env["PI_NO_PTY"] = "1"
    env.update(extra)
    return env


def parse_events(stdout: str) -> tuple[list[dict[str, Any]], int]:
    events: list[dict[str, Any]] = []
    bad = 0
    for line in stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            bad += 1
            continue
        if isinstance(obj, dict):
            events.append(obj)
        else:
            bad += 1
    return events, bad


def _is_tool_error(event: dict[str, Any]) -> bool:
    result = event.get("result") or {}
    if result.get("isError") is True:
        return True
    details = result.get("details") or {}
    if details.get("timedOut") is True:
        return True
    exit_code = details.get("exitCode")
    return isinstance(exit_code, int) and exit_code != 0


def parse_metrics(events: list[dict[str, Any]]) -> tuple[dict[str, Any], str]:
    """Extract requests, tool calls, failures, usage and final text."""
    assistant_msgs: list[dict[str, Any]] = []
    tool_results: list[dict[str, Any]] = []
    for event in events:
        if event.get("type") != "message_end":
            continue
        msg = event.get("message") or {}
        role = msg.get("role")
        if role == "assistant":
            assistant_msgs.append(msg)
        elif role == "toolResult":
            tool_results.append(msg)

    requests = len(assistant_msgs)
    requested_calls: list[dict[str, Any]] = []
    batches: list[int] = []
    stop_reasons: dict[str, int] = {}
    usage_totals = {
        "input": 0,
        "output": 0,
        "cacheRead": 0,
        "cacheWrite": 0,
        "totalTokens": 0,
        "reasoningTokens": 0,
        "cost_input": 0.0,
        "cost_output": 0.0,
        "cost_cacheRead": 0.0,
        "cost_cacheWrite": 0.0,
        "cost_total": 0.0,
    }
    model_duration_ms = 0.0
    ttft_ms = 0.0
    final_text = ""
    aborted_requests = 0
    provider_error_messages: list[str] = []

    for msg in assistant_msgs:
        stop = str(msg.get("stopReason") or "unknown")
        stop_reasons[stop] = stop_reasons.get(stop, 0) + 1
        if stop == "aborted" or msg.get("errorMessage"):
            aborted_requests += 1
            message = str(msg.get("errorMessage") or stop)
            if message not in provider_error_messages:
                provider_error_messages.append(message[:300])
        content = msg.get("content") or []
        batch_calls = []
        texts: list[str] = []
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "toolCall":
                call = {
                    "id": block.get("id"),
                    "name": block.get("name"),
                    "arguments": block.get("arguments"),
                }
                requested_calls.append(call)
                batch_calls.append(call)
            elif block.get("type") == "text":
                texts.append(str(block.get("text") or ""))
        if batch_calls:
            batches.append(len(batch_calls))
        if texts:
            final_text = "\n".join(texts).strip()
        usage = msg.get("usage") or {}
        for field in ("input", "output", "cacheRead", "cacheWrite", "totalTokens", "reasoningTokens"):
            value = usage.get(field)
            if isinstance(value, (int, float)):
                usage_totals[field] += int(value)
        cost = usage.get("cost") or {}
        for field in ("input", "output", "cacheRead", "cacheWrite", "total"):
            value = cost.get(field)
            if isinstance(value, (int, float)):
                usage_totals[f"cost_{field}"] += float(value)
        if isinstance(msg.get("duration"), (int, float)):
            model_duration_ms += float(msg["duration"])
        if isinstance(msg.get("ttft"), (int, float)):
            ttft_ms += float(msg["ttft"])

    # Tool executions: events carry wall time and success metadata.
    executed_events = [e for e in events if e.get("type") == "tool_execution_end"]
    executed_calls: list[str] = []
    tool_errors: dict[str, int] = {}
    tool_error_kinds: dict[str, int] = {}
    bash_wall_ms = 0.0
    bash_commands: list[str] = []
    full_bash_commands: list[str] = []
    bash_output_chars = 0
    started_by_id: dict[str, str] = {}
    lint_invocations = 0
    lint_errors = 0
    test_invocations = 0
    test_errors = 0
    started_bash = [
        e for e in events if e.get("type") == "tool_execution_start" and e.get("toolName") == "bash"
    ]
    for e in started_bash:
        command = str((e.get("args") or {}).get("command", ""))
        if command:
            full_bash_commands.append(command)
            bash_commands.append(command[:300])
            call_id = e.get("toolCallId")
            if call_id:
                started_by_id[str(call_id)] = command

    for event in executed_events:
        name = str(event.get("toolName") or "unknown")
        executed_calls.append(name)
        result = event.get("result") or {}
        details = result.get("details") or {}
        command = started_by_id.get(str(event.get("toolCallId") or ""), "")
        if command:
            if re.search(
                r"(?:^|[;&|()]|\bthen\b|\bdo\b)\s*(?:shellcheck\b|ruff\s+(?:check|format)\b|python3?\s+-m\s+ruff\b|mypy\b|flake8\b|pyright\b)",
                command,
            ):
                lint_invocations += 1
                if _is_tool_error(event):
                    lint_errors += 1
            if re.search(
                r"(?:^|[;&|()]|\bthen\b|\bdo\b)\s*(?:python3?\s+-m\s+)?(?:unittest|pytest)\b",
                command,
            ):
                test_invocations += 1
                if _is_tool_error(event):
                    test_errors += 1
        if _is_tool_error(event):
            tool_errors[name] = tool_errors.get(name, 0) + 1
            kind = details.get("errorKind") or (
                f"exit_{details.get('exitCode')}" if details.get("exitCode") not in (None, 0) else "error"
            )
            tool_error_kinds[f"{name}:{kind}"] = tool_error_kinds.get(f"{name}:{kind}", 0) + 1
        if isinstance(details.get("wallTimeMs"), (int, float)):
            if name == "bash":
                bash_wall_ms += float(details["wallTimeMs"])
        if name == "bash":
            content = result.get("content") or []
            if isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        bash_output_chars += len(str(block.get("text") or ""))

    # Fallback: toolResult messages carry isError too; reconcile only when the
    # execution event lacked an isError marker (defensive for older OMP builds).
    if not executed_events and tool_results:
        for msg in tool_results:
            name = str(msg.get("toolName") or "unknown")
            executed_calls.append(name)
            if msg.get("isError") is True:
                tool_errors[name] = tool_errors.get(name, 0) + 1

    # Tool names requested vs actually executed.
    requested_by_name: dict[str, int] = {}
    for call in requested_calls:
        name = str(call.get("name") or "unknown")
        requested_by_name[name] = requested_by_name.get(name, 0) + 1

    executed_by_name: dict[str, int] = {}
    for name in executed_calls:
        executed_by_name[name] = executed_by_name.get(name, 0) + 1

    # Owned-dialect calls synthesize ptc_* ids; native/healed calls use call_*.
    inband_ids = sum(
        1 for call in requested_calls if str(call.get("id") or "").startswith("ptc_")
    )
    thinking_events = [
        {
            "level": e.get("thinkingLevel"),
            "configured": e.get("configured"),
            "resolved": e.get("resolved"),
        }
        for e in events
        if e.get("type") == "thinking_level_changed"
    ]

    # Peak-list normalized costs.
    cost_peak_cached = (
        usage_totals["input"] * PRICE_IN
        + usage_totals["cacheRead"] * PRICE_CACHE_READ
        + usage_totals["cacheWrite"] * PRICE_IN
        + usage_totals["output"] * PRICE_OUT
    ) / 1_000_000
    cost_peak_uncached = (
        (usage_totals["input"] + usage_totals["cacheRead"] + usage_totals["cacheWrite"]) * PRICE_IN
        + usage_totals["output"] * PRICE_OUT
    ) / 1_000_000

    metrics = {
        "model_requests": requests,
        "requested_tool_calls": len(requested_calls),
        "executed_tool_calls": len(executed_calls),
        "tool_calls_by_name": requested_by_name,
        "executed_by_name": executed_by_name,
        "bash_calls": requested_by_name.get("bash", 0),
        "edit_calls": requested_by_name.get("edit", 0),
        "read_calls": requested_by_name.get("read", 0),
        "write_calls": requested_by_name.get("write", 0),
        "glob_calls": requested_by_name.get("glob", 0),
        "grep_calls": requested_by_name.get("grep", 0),
        "todo_calls": requested_by_name.get("todo", 0),
        "parallel_batches": sum(1 for n in batches if n > 1),
        "max_batch": max(batches) if batches else 0,
        "inband_tool_call_ids": inband_ids,
        "thinking_levels": thinking_events,
        "tool_errors_total": sum(tool_errors.values()),
        "tool_errors_by_name": tool_errors,
        "tool_error_kinds": tool_error_kinds,
        "bash_wall_ms": round(bash_wall_ms, 1),
        "model_duration_ms": round(model_duration_ms, 1),
        "ttft_ms": round(ttft_ms, 1),
        "stop_reasons": stop_reasons,
        "aborted_requests": aborted_requests,
        "provider_error_messages": provider_error_messages,
        "input_tokens": usage_totals["input"],
        "output_tokens": usage_totals["output"],
        "cache_read_tokens": usage_totals["cacheRead"],
        "cache_write_tokens": usage_totals["cacheWrite"],
        "total_tokens": usage_totals["totalTokens"],
        "reasoning_tokens": usage_totals["reasoningTokens"],
        "prompt_tokens_total": (
            usage_totals["input"] + usage_totals["cacheRead"] + usage_totals["cacheWrite"]
        ),
        "cost_reported_usd": round(usage_totals["cost_total"], 8),
        "cost_peak_cached_usd": round(cost_peak_cached, 8),
        "cost_peak_uncached_usd": round(cost_peak_uncached, 8),
        "bash_commands": bash_commands[:40],
        "bash_command_chars": sum(len(command) for command in full_bash_commands),
        "bash_command_lines": sum(command.count("\n") + 1 for command in full_bash_commands),
        "bash_compound_calls": sum(
            1
            for command in full_bash_commands
            if re.search(r"&&|\|\||[;|]", command)
        ),
        "bash_loop_calls": sum(
            1
            for command in full_bash_commands
            if re.search(r"\b(for\s+\w+\s+in|while)\b", command)
        ),
        "bash_heredoc_calls": sum(1 for command in full_bash_commands if "<<" in command),
        "bash_temp_script_calls": sum(
            1
            for command in full_bash_commands
            if re.search(r"/(?:tmp|var/tmp)/\S*\.(?:sh|py)\b|\bmktemp\b", command)
        ),
        "bash_temp_script_rm_calls": sum(
            1
            for command in full_bash_commands
            if re.search(r"\brm\b[^\n]*(?:/tmp/|/var/tmp/)", command)
        ),
        "bash_inline_python_calls": sum(
            1
            for command in full_bash_commands
            if re.search(r"\bpython3?\b.*(\s-c\b|<<)", command)
        ),
        "bash_output_chars": bash_output_chars,
        "lint_invocations": lint_invocations,
        "lint_errors": lint_errors,
        "test_invocations": test_invocations,
        "test_errors": test_errors,
    }
    return metrics, final_text


def _run_process(
    cmd: list[str],
    cwd: Path,
    env: dict[str, str],
    timeout: float,
) -> tuple[int | None, str, str, bool, float]:
    start = time.monotonic()
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    timed_out = False
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
        code = proc.returncode
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        stdout, stderr = proc.communicate()
        code = None
    wall = time.monotonic() - start
    return code, stdout, stderr, timed_out, wall


def _resolve_selection(args: argparse.Namespace) -> tuple[list[str], list[str], int]:
    phase = PHASES.get(args.phase, {})
    config_ids = args.configs.split(",") if args.configs else list(phase.get("configs", ["baseline"]))
    task_ids = args.tasks.split(",") if args.tasks else list(phase.get("tasks", ["fix_calc"]))
    reps = args.reps if args.reps is not None else int(phase.get("reps", 1))
    if config_ids == ["all"]:
        config_ids = list(CONFIGS.keys())
    if task_ids == ["all"]:
        task_ids = list(ALL_TASKS)
    for cid in config_ids:
        if cid not in CONFIGS:
            raise SystemExit(f"unknown config {cid!r}; choose from {', '.join(CONFIGS)}")
    for tid in task_ids:
        if tid not in TASKS:
            raise SystemExit(f"unknown task {tid!r}; choose from {', '.join(TASKS)}")
    return config_ids, task_ids, reps


def _omp_version() -> str:
    try:
        return subprocess.check_output(["omp", "--version"], text=True, timeout=10).strip()
    except Exception as exc:  # pragma: no cover - diagnostics only
        return f"unavailable ({exc})"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--phase", choices=sorted(PHASES), default="pilot")
    parser.add_argument("--configs", help="Comma-separated config ids, or 'all'.")
    parser.add_argument("--tasks", help="Comma-separated task ids, or 'all'.")
    parser.add_argument("--reps", type=int, help="Replicates per (config, task).")
    parser.add_argument("--out-dir", default="results", help="Directory for runs.jsonl and artifacts.")
    parser.add_argument("--timeout", type=float, default=150.0, help="Hard subprocess timeout in seconds.")
    parser.add_argument("--max-time", type=float, default=120.0, help="OMP --max-time in seconds.")
    parser.add_argument("--max-cost", type=float, default=0.15, help="OMP --max-cost per run, USD.")
    parser.add_argument("--seed", type=int, default=20261218, help="Run-order shuffling seed.")
    parser.add_argument("--resume", action="store_true", help="Skip runs whose result.json already exists.")
    parser.add_argument("--dry-run", action="store_true", help="Print the planned runs and exit.")
    args = parser.parse_args()

    if not os.environ.get("DEEPSEEK_API_KEY"):
        raise SystemExit("DEEPSEEK_API_KEY is not set; the runner needs it for isolated headless runs.")

    config_ids, task_ids, reps = _resolve_selection(args)
    planned: list[dict[str, Any]] = []
    for cid in config_ids:
        for tid in task_ids:
            for rep in range(1, reps + 1):
                planned.append({"config": cid, "task": tid, "replicate": rep})
    rng = random.Random(args.seed)
    rng.shuffle(planned)

    out_dir = Path(args.out_dir).resolve()
    if args.dry_run:
        try:
            print(f"{len(planned)} runs -> {out_dir}")
            for i, item in enumerate(planned, 1):
                print(f"{i:3d} {item['config']} / {item['task']} / r{item['replicate']}")
        except BrokenPipeError:
            pass
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    runs_dir = out_dir / "runs"
    runs_dir.mkdir(exist_ok=True)
    agent_dir = out_dir / "agent"
    agent_dir.mkdir(exist_ok=True)
    results_path = out_dir / "runs.jsonl"

    manifest = {
        "started_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "omp_version": _omp_version(),
        "model": MODEL,
        "configs": config_ids,
        "tasks": task_ids,
        "reps": reps,
        "seed": args.seed,
        "timeout_sec": args.timeout,
        "max_time_sec": args.max_time,
        "max_cost_usd": args.max_cost,
        "base_settings": BASE_SETTINGS,
        "base_flags": BASE_FLAGS,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(
        f"running {len(planned)} runs: {len(config_ids)} configs x {len(task_ids)} tasks x {reps} reps",
        flush=True,
    )

    done = 0
    for order, item in enumerate(planned, 1):
        cid, tid, rep = item["config"], item["task"], item["replicate"]
        run_id = f"{cid}__{tid}__r{rep}"
        run_dir = runs_dir / run_id
        result_file = run_dir / "result.json"
        if args.resume and result_file.is_file():
            print(f"[{order}/{len(planned)}] skip {run_id} (exists)", flush=True)
            continue

        if run_dir.exists():
            shutil.rmtree(run_dir)
        run_dir.mkdir(parents=True)
        workspace = run_dir / "workspace"
        workspace.mkdir()
        session_dir = run_dir / "session"
        session_dir.mkdir()

        protected = setup_task(tid, workspace)

        spec = CONFIGS[cid]
        settings = deep_merge(BASE_SETTINGS, spec["settings"])
        overlay_path = run_dir / "overlay.yml"
        overlay_path.write_text(dump_yaml(settings), encoding="utf-8")

        thinking = spec.get("thinking") or settings.get("defaultThinkingLevel", "auto")
        tools = spec.get("tools") or ["bash", "edit", "read", "write", "glob", "grep"]

        cmd = [
            "omp",
            "--model",
            MODEL,
            "--thinking",
            thinking,
            "--cwd",
            str(workspace),
            "--config",
            str(overlay_path),
            "--session-dir",
            str(session_dir),
            "--no-tools",
            "--tools",
            ",".join(tools),
            *BASE_FLAGS,
            "--max-time",
            f"{args.max_time:g}s",
            "--max-cost",
            f"{args.max_cost:g}",
        ]
        append_prompt = spec.get("append_system_prompt")
        if append_prompt:
            prompt_file = run_dir / "append_system_prompt.txt"
            prompt_file.write_text(append_prompt, encoding="utf-8")
            cmd += ["--append-system-prompt", str(prompt_file)]
        cmd.append(TASKS[tid]["prompt"])

        env = clean_env(agent_dir, spec.get("env") or {})
        started_at = dt.datetime.now(dt.timezone.utc).isoformat()
        code, stdout, stderr, timed_out, wall_sec = _run_process(cmd, workspace, env, args.timeout)
        ended_at = dt.datetime.now(dt.timezone.utc).isoformat()

        (run_dir / "stdout.jsonl").write_text(stdout, encoding="utf-8")
        (run_dir / "stderr.txt").write_text(stderr, encoding="utf-8")
        (run_dir / "command.json").write_text(json.dumps(cmd, indent=2) + "\n", encoding="utf-8")
        (run_dir / "settings.yml").write_text(dump_yaml(settings), encoding="utf-8")

        events, bad_json_lines = parse_events(stdout)
        metrics, final_text = parse_metrics(events)
        verify = verify_task(
            tid, workspace, protected, final_text, events, config_id=cid
        )

        result = {
            "run_id": run_id,
            "order": order,
            "config": cid,
            "task": tid,
            "replicate": rep,
            "started_at": started_at,
            "ended_at": ended_at,
            "exit_code": code,
            "timed_out": timed_out,
            "wall_sec": round(wall_sec, 3),
            "bad_json_lines": bad_json_lines,
            "stderr_tail": stderr[-2000:],
            "final_text": final_text[-2000:],
            "success": bool(verify["success"]),
            "checks": verify["checks"],
            "metrics": metrics,
            "config_spec": {
                "description": spec["description"],
                "thinking": thinking,
                "tools": tools,
                "settings_overrides": spec["settings"],
                "env": spec["env"],
                "append_system_prompt": bool(append_prompt),
            },
            "model": MODEL,
            "workspace": str(workspace),
        }
        result_file.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        with results_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(result, ensure_ascii=False) + "\n")

        m = metrics
        status = "OK " if result["success"] else "FAIL"
        print(
            f"[{order}/{len(planned)}] {status} {run_id} "
            f"exit={code} calls={m['requested_tool_calls']} (bash={m['bash_calls']} edit={m['edit_calls']}) "
            f"req={m['model_requests']} tok={m['total_tokens']} "
            f"cost=${m['cost_reported_usd']:.5f} wall={wall_sec:.1f}s",
            flush=True,
        )
        done += 1

    print(f"done: {done} new runs; results -> {results_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
