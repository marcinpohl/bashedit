#!/usr/bin/env python3
"""Aggregate experiment results into a markdown/CSV report and Pareto frontier.

Usage:
    python3 harness/analyze.py results/runs.jsonl
    python3 harness/analyze.py results --out results/analysis
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


def _num(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) else None


def _median(values: list[float]) -> float | None:
    return statistics.median(values) if values else None


def _mean(values: list[float]) -> float | None:
    return statistics.fmean(values) if values else None


def _quantile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    s = sorted(values)
    if len(s) == 1:
        return s[0]
    pos = (len(s) - 1) * q
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return s[lo]
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def _wilson(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def _fmt(value: float | None, digits: int = 2) -> str:
    if value is None:
        return "n/a"
    return f"{value:.{digits}f}"


def _load(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if path.is_dir():
        candidates = [path / "runs.jsonl"] + sorted(path.glob("*/runs.jsonl"))
        for candidate in candidates:
            if candidate.is_file():
                path = candidate
                break
    if path.is_file() and path.suffix == ".jsonl":
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    elif path.is_dir():
        for f in sorted(path.rglob("result.json")):
            rows.append(json.loads(f.read_text(encoding="utf-8")))
    else:
        raise SystemExit(f"no results found at {path}")
    # Deduplicate by run_id, keeping the newest line/file order.
    by_id: dict[str, dict[str, Any]] = {}
    for row in rows:
        by_id[str(row.get("run_id"))] = row
    return list(by_id.values())


def aggregate(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[tuple[str, str], list[dict[str, Any]]]]:
    by_config: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_task: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_config[row["config"]].append(row)
        by_task[(row["config"], row["task"])].append(row)

    summaries: list[dict[str, Any]] = []
    for config, runs in sorted(by_config.items()):
        n = len(runs)
        successes = [r for r in runs if r.get("success")]
        n_success = len(successes)
        success_rate = n_success / n if n else 0.0
        wilson_lo, wilson_hi = _wilson(n_success, n)

        def m(run: dict[str, Any], *path: str) -> float | None:
            cur: Any = run
            for key in path:
                if not isinstance(cur, dict):
                    return None
                cur = cur.get(key)
            return _num(cur)

        calls_all = [x for r in runs if (x := m(r, "metrics", "requested_tool_calls")) is not None]
        calls_ok = [x for r in successes if (x := m(r, "metrics", "requested_tool_calls")) is not None]
        reqs_all = [x for r in runs if (x := m(r, "metrics", "model_requests")) is not None]
        reqs_ok = [x for r in successes if (x := m(r, "metrics", "model_requests")) is not None]
        bash_ok = [x for r in successes if (x := m(r, "metrics", "bash_calls")) is not None]
        edit_ok = [x for r in successes if (x := m(r, "metrics", "edit_calls")) is not None]
        wall_all = [x for r in runs if (x := m(r, "wall_sec")) is not None]
        wall_ok = [x for r in successes if (x := m(r, "wall_sec")) is not None]
        tok_ok = [x for r in successes if (x := m(r, "metrics", "total_tokens")) is not None]
        cost_all = [x for r in runs if (x := m(r, "metrics", "cost_reported_usd")) is not None]
        cost_ok = [x for r in runs if (x := m(r, "metrics", "cost_reported_usd")) is not None]
        peak_cached_all = [x for r in runs if (x := m(r, "metrics", "cost_peak_cached_usd")) is not None]
        peak_uncached_all = [x for r in runs if (x := m(r, "metrics", "cost_peak_uncached_usd")) is not None]
        cache_read = sum((m(r, "metrics", "cache_read_tokens") or 0) for r in runs)
        prompt_total = sum((m(r, "metrics", "prompt_tokens_total") or 0) for r in runs)
        cache_rate = cache_read / prompt_total if prompt_total else None

        edit_calls_exec = sum(int(m(r, "metrics", "executed_by_name", "edit") or 0) for r in runs)
        edit_errors = sum(int(m(r, "metrics", "tool_errors_by_name", "edit") or 0) for r in runs)
        bash_calls_exec = sum(int(m(r, "metrics", "executed_by_name", "bash") or 0) for r in runs)
        bash_errors = sum(int(m(r, "metrics", "tool_errors_by_name", "bash") or 0) for r in runs)
        total_calls_exec = sum(int(m(r, "metrics", "executed_tool_calls") or 0) for r in runs)
        total_errors = sum(int(m(r, "metrics", "tool_errors_total") or 0) for r in runs)
        inband_ids = sum(int(m(r, "metrics", "inband_tool_call_ids") or 0) for r in runs)
        total_requested_calls = sum(
            int(m(r, "metrics", "requested_tool_calls") or 0) for r in runs
        )

        total_cost = sum(cost_ok)
        total_peak_cached = sum(peak_cached_all)
        total_peak_uncached = sum(peak_uncached_all)

        summaries.append(
            {
                "config": config,
                "n": n,
                "successes": n_success,
                "success_rate": success_rate,
                "success_ci_lo": wilson_lo,
                "success_ci_hi": wilson_hi,
                "timeouts": sum(1 for r in runs if r.get("timed_out")),
                "aborted_runs": sum(
                    1 for r in runs if int(m(r, "metrics", "aborted_requests") or 0) > 0
                ),
                "nonzero_exits": sum(1 for r in runs if r.get("exit_code") not in (0, None)),
                "tool_calls_mean_all": _mean(calls_all),
                "tool_calls_median_all": _median(calls_all),
                "tool_calls_mean_success": _mean(calls_ok),
                "tool_calls_median_success": _median(calls_ok),
                "tool_calls_q1_success": _quantile(calls_ok, 0.25),
                "tool_calls_q3_success": _quantile(calls_ok, 0.75),
                "model_requests_mean_success": _mean(reqs_ok),
                "model_requests_median_success": _median(reqs_ok),
                "bash_calls_median_success": _median(bash_ok),
                "edit_calls_median_success": _median(edit_ok),
                "wall_sec_median_all": _median(wall_all),
                "wall_sec_median_success": _median(wall_ok),
                "tokens_median_success": _median(tok_ok),
                "cost_reported_mean_all": _mean(cost_all),
                "cost_reported_per_success": total_cost / n_success if n_success else None,
                "cost_peak_cached_mean_all": _mean(peak_cached_all),
                "cost_peak_cached_per_success": total_peak_cached / n_success if n_success else None,
                "cost_peak_uncached_per_success": total_peak_uncached / n_success if n_success else None,
                "cache_read_ratio": cache_rate,
                "edit_error_rate": edit_errors / edit_calls_exec if edit_calls_exec else 0.0,
                "bash_error_rate": bash_errors / bash_calls_exec if bash_calls_exec else 0.0,
                "tool_error_rate": total_errors / total_calls_exec if total_calls_exec else 0.0,
                "inband_call_ratio": inband_ids / total_requested_calls if total_requested_calls else 0.0,
                "total_cost_reported": total_cost,
            }
        )
    return summaries, by_task


def dominated(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """True if a dominates b on the four primary objectives.

    Objectives: maximize success_rate; minimize calls, cost, wall time (all
    conditional on successful runs, so failed cheap runs do not look efficient).
    """
    if a["successes"] == 0:
        return False
    if b["successes"] == 0:
        return True
    objectives_a = [
        a["success_rate"],
        -(a["tool_calls_median_success"] or float("inf")),
        -(a["cost_peak_cached_per_success"] or float("inf")),
        -(a["wall_sec_median_success"] or float("inf")),
    ]
    objectives_b = [
        b["success_rate"],
        -(b["tool_calls_median_success"] or float("inf")),
        -(b["cost_peak_cached_per_success"] or float("inf")),
        -(b["wall_sec_median_success"] or float("inf")),
    ]
    # Treat tiny floating differences as ties.
    ge = all(x >= y - 1e-12 for x, y in zip(objectives_a, objectives_b))
    gt = any(x > y + 1e-12 for x, y in zip(objectives_a, objectives_b))
    return ge and gt


def pareto_frontier(summaries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    frontier = []
    for a in summaries:
        if a["successes"] == 0:
            continue
        if not any(dominated(b, a) for b in summaries if b is not a):
            frontier.append(a)
    return sorted(frontier, key=lambda s: (-s["success_rate"], s["tool_calls_median_success"] or 1e9))


def pairwise(rows: list[dict[str, Any]], baseline: str = "baseline") -> list[dict[str, Any]]:
    rows_by_config: dict[str, dict[tuple[str, int], dict[str, Any]]] = defaultdict(dict)
    for row in rows:
        rows_by_config[row["config"]][(row["task"], int(row["replicate"]))] = row
    base = rows_by_config.get(baseline)
    if not base:
        return []
    out = []
    for config, entries in sorted(rows_by_config.items()):
        if config == baseline:
            continue
        pairs = [(base[k], entries[k]) for k in entries if k in base]
        if not pairs:
            continue
        wins = sum(1 for a, b in pairs if b.get("success") and not a.get("success"))
        losses = sum(1 for a, b in pairs if a.get("success") and not b.get("success"))
        both_success = [(a, b) for a, b in pairs if a.get("success") and b.get("success")]
        cost_delta = [
            (b["metrics"]["cost_peak_cached_usd"] - a["metrics"]["cost_peak_cached_usd"])
            for a, b in pairs
        ]
        wall_delta = [(b["wall_sec"] - a["wall_sec"]) for a, b in pairs]
        call_delta_success = [
            (b["metrics"]["requested_tool_calls"] - a["metrics"]["requested_tool_calls"])
            for a, b in both_success
        ]
        out.append(
            {
                "config": config,
                "pairs": len(pairs),
                "success_wins_vs_baseline": wins,
                "success_losses_vs_baseline": losses,
                "success_delta_pp": 100.0 * (wins - losses) / len(pairs),
                "both_success_pairs": len(both_success),
                "calls_delta_median_both_success": _median(call_delta_success),
                "cost_delta_mean_all_usd": _mean(cost_delta),
                "wall_delta_mean_all_sec": _mean(wall_delta),
            }
        )
    return out


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str] | None = None) -> None:
    if not rows:
        return
    fields = fields or list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_markdown(
    summaries: list[dict[str, Any]],
    frontier: list[dict[str, Any]],
    pairs: list[dict[str, Any]],
    rows: list[dict[str, Any]],
) -> str:
    lines: list[str] = []
    lines.append("# DeepSeek Flash x OMP tool-call experiment")
    lines.append("")
    lines.append(f"Runs: **{len(rows)}** across **{len(summaries)}** configurations.")
    lines.append("")
    lines.append("## Configuration summary")
    lines.append("")
    lines.append(
        "| config | n | success | aborts | calls (ok, median) | calls Q1-Q3 | requests (ok) | bash/edit (ok) | "
        "cost/success (peak norm) | cost/run (reported) | wall ok (s) | tokens ok | edit err | cache |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in sorted(summaries, key=lambda x: (-x["success_rate"], x["tool_calls_median_success"] or 1e9)):
        ci = f"{s['successes']}/{s['n']} ({100*s['success_rate']:.1f}%) [{100*s['success_ci_lo']:.0f}-{100*s['success_ci_hi']:.0f}]"
        calls = f"{_fmt(s['tool_calls_median_success'], 1)}"
        q = f"{_fmt(s['tool_calls_q1_success'], 1)}-{_fmt(s['tool_calls_q3_success'], 1)}"
        be = f"{_fmt(s['bash_calls_median_success'], 1)}/{_fmt(s['edit_calls_median_success'], 1)}"
        cps = s["cost_peak_cached_per_success"]
        cps_text = f"${cps:.5f}" if cps is not None else "n/a"
        cpa = s["cost_reported_mean_all"] or 0.0
        lines.append(
            "| {cfg} | {n} | {ci} | {aborts} | {calls} | {q} | {req} | {be} | {cps} | ${cpa:.5f} | "
            "{wall} | {tok} | {editerr:.1%} | {cache:.1%} |".format(
                cfg=s["config"],
                n=s["n"],
                ci=ci,
                aborts=s.get("aborted_runs", 0),
                calls=calls,
                q=q,
                req=_fmt(s["model_requests_median_success"], 1),
                be=be,
                cps=cps_text,
                cpa=cpa,
                wall=_fmt(s["wall_sec_median_success"], 1),
                tok=_fmt(s["tokens_median_success"], 0),
                editerr=s["edit_error_rate"],
                cache=s["cache_read_ratio"] or 0.0,
            )
        )
    lines.append("")
    lines.append("Cost/success uses peak-list prices (no tariff or cache discount). Cost/run uses OMP-reported cost including cache and time-of-day pricing.")
    lines.append("")
    lines.append("## Pareto frontier")
    lines.append("")
    lines.append("Non-dominated on: success rate ↑, median calls on success ↓, peak-normalized cost per success ↓, median wall time on success ↓.")
    lines.append("")
    if frontier:
        lines.append("| config | success | calls (ok) | cost/success | wall (ok, s) |")
        lines.append("|---|---:|---:|---:|---:|")
        for s in frontier:
            cps = s["cost_peak_cached_per_success"]
            cps_text = f"${cps:.5f}" if cps is not None else "n/a"
            lines.append(
                f"| {s['config']} | {s['successes']}/{s['n']} ({100*s['success_rate']:.1f}%) | "
                f"{_fmt(s['tool_calls_median_success'], 1)} | {cps_text} | "
                f"{_fmt(s['wall_sec_median_success'], 1)} |"
            )
    else:
        lines.append("No configuration produced a successful run.")
    lines.append("")
    if pairs:
        lines.append("## Paired comparison vs baseline")
        lines.append("")
        lines.append("Pairs match on task and replicate; positive success delta means more solved tasks than baseline.")
        lines.append("")
        lines.append("| config | pairs | success Δ (pp) | W/L | calls Δ (both ok) | cost Δ/run | wall Δ/run (s) |")
        lines.append("|---|---:|---:|---:|---:|---:|---:|")
        for p in sorted(pairs, key=lambda x: -x["success_delta_pp"]):
            lines.append(
                f"| {p['config']} | {p['pairs']} | {p['success_delta_pp']:+.1f} | "
                f"{p['success_wins_vs_baseline']}/{p['success_losses_vs_baseline']} | "
                f"{_fmt(p['calls_delta_median_both_success'], 1)} | "
                f"{p['cost_delta_mean_all_usd']:+.5f} | {p['wall_delta_mean_all_sec']:+.1f} |"
            )
        lines.append("")
    lines.append("## Reading notes")
    lines.append("")
    lines.append("- Success is verified from the workspace (tests/check/answer), never from the model's self-report.")
    lines.append("- Calls count requested tool calls; requests count assistant model responses (a batch of parallel calls is one response).")
    lines.append("- `cache` is the share of prompt tokens served from DeepSeek's prompt cache; compare `peak norm` cost to avoid cache-luck and peak/off-peak tariff distortion.")
    lines.append("- Small screening samples have wide intervals. Use the frontier to choose finalists, then run more fresh replicates on all tasks.")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results", nargs="?", default="results", help="runs.jsonl, a run directory, or a results directory.")
    parser.add_argument("--out", help="Output directory (default: directory containing runs.jsonl).")
    parser.add_argument("--baseline", default="baseline", help="Baseline config id for paired comparisons.")
    args = parser.parse_args()

    path = Path(args.results)
    out_dir = Path(args.out) if args.out else (path if path.is_dir() else path.parent)
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = _load(path)
    if not rows:
        raise SystemExit("no runs found")
    summaries, by_task = aggregate(rows)
    frontier = pareto_frontier(summaries)
    pairs = pairwise(rows, args.baseline)

    write_csv(out_dir / "summary.csv", summaries)
    by_task_rows = []
    for (config, task), runs in sorted(by_task.items()):
        n = len(runs)
        successes = [r for r in runs if r.get("success")]
        by_task_rows.append(
            {
                "config": config,
                "task": task,
                "n": n,
                "successes": len(successes),
                "success_rate": len(successes) / n if n else 0.0,
                "tool_calls_median_success": _median(
                    [float(r["metrics"]["requested_tool_calls"]) for r in successes]
                ),
                "model_requests_median_success": _median(
                    [float(r["metrics"]["model_requests"]) for r in successes]
                ),
                "cost_peak_cached_mean_all": _mean(
                    [float(r["metrics"]["cost_peak_cached_usd"]) for r in runs]
                ),
                "wall_sec_median_success": _median([float(r["wall_sec"]) for r in successes]),
            }
        )
    write_csv(out_dir / "by_task.csv", by_task_rows)
    write_csv(out_dir / "pairwise.csv", pairs)
    write_csv(out_dir / "pareto.csv", frontier)
    (out_dir / "summary.json").write_text(json.dumps(summaries, indent=2) + "\n", encoding="utf-8")

    report = render_markdown(summaries, frontier, pairs, rows)
    (out_dir / "report.md").write_text(report, encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
