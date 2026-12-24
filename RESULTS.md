# DeepSeek Flash with OMP: recommendations and results

This file covers OMP 19.8.12 and 19.8.2 runs. Current results in
[Current results: OMP 19.8.12](#current-results-omp-19812) are from OMP 19.8.12,
`deepseek/deepseek-flash` (`--thinking auto`), 2026-12-24. Earlier results in
[Earlier results: OMP 19.8.2](#earlier-results-omp-1982) cover the 19.8.2
batches (`deepseek/deepseek-flash`, off-peak DeepSeek pricing, 2026-12-18).
Full per-run data is in each `results/*/runs.jsonl`; generated reports are in
each `results/*/report.md` (`analysis/report.md` for legacy batches). Under OMP
19.8.12, DeepSeek's official API ignores in-band `tools.format` values and
refuses text-emitted tool calls/edits, so `format_deepseek` and `textcalls_off`
were removed and the configurations were regenerated in
`results/omp_19_8_12_all/`.

## Recommendations

### Settings

| Use | Evidence | Why it matters |
|---|---|---|
| **Native tool calls:** keep `tools.format: auto`; do not use owned DSML dialects on this endpoint | Official DeepSeek API ignores in-band `tools.format` and refuses text-emitted tool calls/edits; `inband_tool_call_ids=0` throughout | In-band arms fail or silently collapse to native behavior on this endpoint |
| **Thinking level:** keep `defaultThinkingLevel: auto` | Screen: `thinking_max` 8.0 calls/+$0.00070 vs baseline; `thinking_high` +$0.00027; `think_off` 5.5 calls/+$0.00030. `auto`/`thinking_low` are efficient | Higher or disabled effort adds calls/cost with no success gain |
| **`bashInterceptor`:** keep off | Screen: `interceptor_on` +2.0 calls, +$0.00045/run, +0.9 s, 47% bash-error rate from policy blocks | Policy blocks reject compound commands and force retries |
| **Edit mode:** keep `sloppy` (`enforceSeenLines: true`, `autoRepair: false`); never emit `@@:repn` without `@@:find` | Screen: `patch` 6.0 calls/+$0.00051; `replace` 6.0/+$0.00013; `edit_hashline_strict` 5.5/+$0.00048 with 10% edit errors; baseline `sloppy` 12.5% but one recoverable parse error | Alternative modes add calls/cost or edit errors; sloppy parse errors are recoverable |
| **Intent tracing:** keep off | Screen: `intent_on` +0.5 calls, +$0.00042/run | Adds cost/latency without a call win |
| **Read summaries:** keep on | `read_nosummary` won the screen (3.5 calls/$0.00115) but failed to transfer to hard tasks (5.0 calls, +0.5 vs baseline) | The screen advantage did not hold on hard tasks |
| **Shell minimizer:** keep on | Screen: `minimizer_off` saved 0.5 calls but cost +$0.00014/run | Disabling it costs more per run |
| **Lint/format prompts:** keep in test gates, not unconditional prompt instructions | Screen: `lint_script_style` +0.00054/run, +2.1 s; `shell_lint_script_style` +1.3 s; no success gain | Prompt lint instructions add calls and time with no success gain |
| **Generic prompt discipline:** avoid; use targeted script instructions | Screen: `prompt_discipline` +1.0 call, +$0.00027/run | Generic discipline raises calls and cost |
| **Default toolset:** leave as is; `toolset_core4` optional only if tool-surface reduction is itself desired | Screen: -1.0 call vs baseline but +$0.00012/run and +0.3 s; no 19.8.12 cost/context win | No 19.8.12 cost/context win |
| **Deployed settings:** no config change to `omp-deepseek-flash.yml` or `apply-deepseek-flash-config` | No setting beat baseline across both 19.8.12 batches; all config differences were efficiency-level | Settings already match the evidence |

### Editing workflow

1. **Mechanical multi-file work: use one scripted edit call.** On hard tasks,
   `python_script_style` minimized rounds (3.0 calls vs baseline 4.0) but cost
   +$0.00016/run; `plain_script_style` matched baseline calls while saving
   $0.00053 and 2.1 s per run. `shell_script_style` matched the call count but
   cost +$0.00088/run (+25% vs baseline), so avoid it unless the work is
   shell-native.
2. **Choose the script prompt by objective:** `python_script_style` for fewest
   model round trips; `plain_script_style` for lowest cost/wall time. Do not
   assume the screen's `read_nosummary` winner will transfer.
3. **Small targeted edits: use `sloppy` `edit`.** Use `@@:open path`, then
   `@@:find` + `@@:rep` (one match) or `@@:repn` (all whole-word matches);
   batch disjoint hunks and repeat `@@:open` for multiple files. Avoid
   `edit.mode=patch` and `edit_hashline_strict`.
4. **Keep `bashInterceptor` off unless policy requires it.** When enabled,
   compound `cat`/`find`/`grep` bash commands are rejected wholesale and force
   retries.

### Evidence limits

Current evidence: **522 runs** on OMP 19.8.12 — 264-config screen (33 configs ×
4 tasks × 2 reps), 120-run hard confirmation (5 configs × 6 hard tasks × 4
reps), and 138-run settings-savings A/B (2 configs × 23 tasks × 3 reps).
Everything solved (522/522); in-band tool-call IDs were 0. These batches
therefore support **efficiency conclusions only**, not success-rate claims:
hard tasks still saturated at 120/120, so success-rate effects require tasks
that actually fail baseline (partial-state failures, stricter hidden tests,
real-repo work) with more replicates.

## Evidence at a glance

| Batch | OMP | Design | Runs | Success | Report cost | Wall | Main result |
|---|---|---:|---:|---:|---:|---:|---|
| 19.8.12 screen | 19.8.12 | 33 configs × 4 tasks × 2 reps | 264 | 264/264 | $0.392 | 29.9 min | All saturated; Pareto: `python_script_style` 2.0 calls/$0.00139, `plain_script_style` 3.0/$0.00128, `read_nosummary` 3.5/$0.00115. Baseline 4.5/$0.00123. |
| 19.8.12 hard confirmation | 19.8.12 | 5 configs × 6 hard tasks × 4 reps | 120 | 120/120 | $0.427 | 23.5 min | `python_script_style` 3.0 calls/$0.00362; `shell_script_style` 3.0/$0.00434; baseline 4.0/$0.00346; `plain_script_style` 4.0/$0.00293; `read_nosummary` 5.0/$0.00343. |
| 19.8.12 settings savings | 19.8.12 | 2 configs × 23 tasks × 3 reps | 138 | 138/138 | $0.202 | — | `deployed` vs `stock_defaults`: both 69/69; saved 0.8 calls, 0.4 requests, 6,801 tokens, $0.00078 peak cost, 0.7 s per run on average. |
| 19.8.2 screen | 19.8.2 | 20 configs × 4 tasks × 2 reps | 160 | 152/160 (`format_deepseek` 0/8; all others 8/8) | $0.108 | 17.1 min | Baseline 4.5 calls, $0.00135 peak cost/success; `thinking_high` 3.5 calls best; in-band `format_deepseek` failed. |
| Focus | 19.8.2 | 4 × 6 × 3 | 72 | 72/72 | $0.040 | 6.9 min | `baseline`, `thinking_high`, `toolset_core4`, `minimizer_off` on all six original tasks; no paired call-count difference vs baseline. |
| Validation/pilot | — | subsets | 35 | used for harness checks only | $0.024 | 2.8 min | — |

## Current results: OMP 19.8.12

Fresh run on OMP 19.8.12: 33 configs × 4 screen tasks × 2 reps = 264 runs,
264/264 success, $0.3918 reported cost, 29.9 min wall, `inband_tool_call_ids=0`
throughout. Report: `results/omp_19_8_12_all/report.md`; raw data:
`results/omp_19_8_12_all/runs.jsonl`.

### Screen efficiency

All 33 configurations solved 8/8 on the saturated screen tasks; the batch
measures call and cost efficiency, not effectiveness. Pareto frontier:

| config | calls (ok, median) | peak cost/success | wall (median) |
|---|---:|---:|---:|
| `python_script_style` | 2.0 | $0.00139 | 5.3 s |
| `plain_script_style` | 3.0 | $0.00128 | 5.6 s |
| `read_nosummary` | 3.5 | $0.00115 | 5.0 s |

`baseline`: 4.5 calls, $0.00123, 6.7 s, 12.5% edit error. Worst call
efficiency: `thinking_max` 8.0, `interceptor_on` 7.5, `tool_calls_style` 6.5.
Small-sample caveat: 2 reps on four saturated tasks are screening evidence only.

### Tool failures

61 tool-error events occurred in 57/264 runs; every one was recovered and no run
failed the task.

| Event | Count | Explanation |
|---|---:|---|
| `bash:exit_1` | 47 | 31 from `scripts/check.sh`, 15 from unittest invocations, 1 inline script — the expected failing-check-then-fix loop |
| `bash` blocked by interceptor | 7 | all in `interceptor_on`; compound commands containing `cat`/`find`/`grep` are rejected wholesale |
| `edit:parse` | 2 | `@@:repn` emitted without a preceding `@@:find` (`baseline`, `toolset_core7`) |
| `read:error` | 2 | invalid read selectors `pipeline.py:-40-` and `pipeline.py:-90-raw` |
| `edit:unknown_tag` | 1 | `edit_hashline_strict`: stale hash `#A1B2` vs current `#C3CD` |
| `bash:exit_5` | 1 | tempfile script ran `cd "$(dirname "$0")"` (`/tmp`) then looked for workspace files there |
| `bash:exit_127` | 1 | `interceptor_on`: `xxd` not installed |

Aggregate edit error rate is **3/217 = 1.4%**; per-config rates such as
baseline's 12.5% are 1/8 and noisy. `interceptor_on` error runs had median 8
calls vs 5 clean (policy blocks force retries). The two sloppy `@@:repn` parse
errors are a repeatable grammar trap, not random flake.

### Most efficient way to edit lines

- **Fewest requests:** one `bash` call that discovers, edits, and tests in a
  script (`python3 - <<'PY'` with `pathlib`/`re`, or a shell heredoc). Prompted
  `python_script_style` and `shell_script_style` both had 2.0 median calls,
  8/8 success; on `rename_total` 1.5 calls vs baseline 5.0, on
  `large_pipeline` 2.5–3.0 vs 5.5, on `shell_fix` 2.5–3.0 vs 4.5. DeepSeek also
  chose `sed -i` for pure identifier renames on its own (2 calls total).
- **If using the `edit` tool:** keep `edit.mode: sloppy`. Use `@@:open path`,
  then `@@:find` literal context and `@@:rep` (one match) or `@@:repn` (all
  whole-word matches); use `@@:before`/`@@:after` for inserts. Batch disjoint
  hunks per file and repeat `@@:open` for multiple files (same repository only).
  Never emit `@@:repn` without its `@@:find` block.
- **Avoid:** `edit.mode=patch` (6.0 calls, 4 edits on `rename_total`, highest
  cost) and `edit_hashline_strict` (5.5 calls, stale-tag error, 8.5 calls on
  `large_pipeline`). `replace` and `apply_patch` did not beat sloppy.
- Caveat: these rankings are from the saturated 4-task screen; confirmed on
  the hard task suite below.

### Hard-task confirmation

Run on OMP 19.8.12: 5 configs × 6 hard tasks × 4 reps = 120 runs, **120/120
success**, $0.4267 reported cost, 23.5 min wall. Results:
`results/hard_confirm_19_8_12/`.

| config | success | calls median | peak cost/success | reported cost/run | wall median | edit errors |
|---|---:|---:|---:|---:|---:|---:|
| `python_script_style` | 24/24 | 3.0 | $0.00362 | $0.00362 | 9.2 s | 0% |
| `shell_script_style` | 24/24 | 3.0 | $0.00434 | $0.00434 | 10.6 s | 0% |
| `baseline` | 24/24 | 4.0 | $0.00346 | $0.00346 | 11.1 s | 0% |
| `plain_script_style` | 24/24 | 4.0 | $0.00293 | $0.00293 | 8.5 s | 0% |
| `read_nosummary` | 24/24 | 5.0 | $0.00343 | $0.00343 | 9.7 s | 0% |

Paired vs baseline: `python_script_style` and `shell_script_style` saved a
median 1.0 call but cost +$0.00016 and +$0.00088 per run respectively;
`plain_script_style` matched calls while saving $0.00053 and 2.1 s per run;
`read_nosummary` did not confirm its screen advantage (+0.5 calls).

- **Hard tasks were also saturated** (120/120), so this confirms call/cost
  efficiency only.
- **Scripted editing still reduces calls, but the cheapest hard-task config is
  `plain_script_style`, not `python_script_style`.** `python_script_style` is
  the call-minimizer (Pareto: 3.0 calls, $0.00362); `plain_script_style` is the
  cost/wall-minimizer (4.0 calls, $0.00293, 8.5 s). `shell_script_style`'s
  extra cost (+25% vs baseline) makes it the weakest scripted choice.
- **The `edit` tool was rarely used on hard tasks:** baseline made only 6 edit
  calls in 24 runs (0 errors), and the scripted styles prompted away or used
  bash scripts. The hard suite therefore confirms the *workflow* result
  (scripted one-call edits beat per-line `edit` round trips), not the `sloppy`
  syntax ranking itself.
- One `baseline` run (`baseline__hidden_psv__r2`) hit a provider `ECONNRESET`
  and retried successfully; recorded as an aborted request, not a task failure.

### Settings savings

A separate 138-run A/B (`results/settings_savings/`) measured the deployed
settings bundle against OMP 19.8.12 defaults for the same keys:

- `deployed`: all 16 settings from `omp-deepseek-flash.yml` /
  `apply-deepseek-flash-config` (model roles excluded; the harness pins the
  model).
- `stock_defaults`: OMP 19.8.12 defaults for those keys with the same harness
  isolation controls applied. Only four keys differ (stock default → deployed):
  `defaultThinkingLevel` (`high` → `auto`), `tools.intentTracing` (`true` →
  `false`), `tools.textToolCalls` (`false` → `true`), and
  `providers.cacheWarming` (`idle` → `off`). The other 12 deployed values
  already match OMP defaults.

Method: `harness/experiment.py` defines the `settings_savings` phase
(`stock_defaults`, `deployed`) on all 23 tasks × 3 reps. Run it and generate the
report with:

```bash
python3 harness/run.py --phase settings_savings --out-dir results/settings_savings --resume
python3 harness/analyze.py results/settings_savings --baseline stock_defaults
```

`make savings` runs both commands. The analyzer matches runs on
`(task, replicate)`, computes success delta over all matched pairs, and credits
savings only where both runs succeeded. Savings are baseline − config, where
positive means saved; totals are sums over matched pairs, and `/run` divides by
contributing pairs. Cost savings use `cost_peak_cached_usd` (fixed peak list
rates with cache discount), not reported tariff cost.

| config | success | calls median | requests median | tokens median | peak cost/success | wall median | edit errors |
|---|---:|---:|---:|---:|---:|---:|---:|
| `deployed` | 69/69 | 4.0 | 4.0 | 30,715 | $0.00253 | 6.9 s | 2.9% |
| `stock_defaults` | 69/69 | 5.0 | 5.0 | 35,221 | $0.00331 | 7.2 s | 0% |

| Savings (baseline − deployed) | Total over 69 pairs | Per run |
|---|---:|---:|
| Calls | 53.0 | 0.8 |
| Model requests | 28.0 | 0.4 |
| Tokens | 469,240 | 6,801 |
| Peak cached cost | $0.05374 | $0.00078 |
| Wall time | 47.9 s | 0.7 s |

Reported cost/run was $0.00127 for `deployed` vs $0.00166 for
`stock_defaults`, $0.0269 lower total reported cost across the batch, and
prompt-cache share was effectively equal (90.8% vs 90.6%). Both arms solved
69/69; `deployed` was the sole Pareto non-dominated configuration, an
efficiency-only result. The 2.9% edit errors in `deployed` were recoverable,
and median `edit` calls were 0 for `deployed` vs 1 for `stock_defaults`.
Savings are attributable to the four-key deployed-vs-defaults bundle, not
individual keys, and come from one 3-replicate batch on the 23-task suite
(`results/settings_savings/report.md`, `savings.csv`).

## Benchmark design

### What is measured

Every run is a fresh task fixture, one headless OMP process, and a deterministic
verifier that never trusts the model's self-report.

| Metric | Definition |
|---|---|
| `success` | Verifier passes: protected files unchanged + tests/check/answer satisfied |
| `requested_tool_calls` | Tool-call blocks in assistant messages (what the model asked for) |
| `executed_tool_calls` | `tool_execution_end` events |
| `model_requests` | Assistant messages / provider responses (parallel calls share one request) |
| `bash_calls`, `edit_calls`, `read_calls`, ... | Per-tool requested counts |
| `edit_error_rate` | Failed edit executions / executed edit calls (`errorKind` recorded) |
| `tool_errors_by_name` | Errors by tool (`exitCode != 0`, `isError`, timeout, edit `errorKind`) |
| `parallel_batches` | Assistant messages containing more than one tool call |
| `inband_tool_call_ids` | Calls whose id starts `ptc_` (owned in-band dialect) |
| `thinking_levels` | `thinking_level_changed` events (`configured` / `resolved`) |
| `input/output/cacheRead/reasoning tokens` | Summed from assistant `usage` |
| `cost_reported_usd` | OMP-reported cost (includes cache discount and peak/off-peak tariff) |
| `cost_peak_cached_usd` | Peak list price with cache discount: `input*$0.30 + cacheRead*$0.006 + output*$1.20` / 1M |
| `cost_peak_uncached_usd` | Peak list price ignoring cache hits (cache-independent work volume) |
| `wall_sec` | OMP process wall time, spawn to exit |
| `model_duration_ms`, `bash_wall_ms` | Provider request time and executed bash time |
| `bash_command_chars/lines`, `bash_compound_calls`, `bash_loop_calls`, `bash_heredoc_calls`, `bash_inline_python_calls` | Size and structure of bash commands, to distinguish one compound/script call from multiple calls |
| `bash_output_chars` | Characters returned by bash tool results |
| `bash_temp_script_calls`, `bash_temp_script_rm_calls` | Detect scripts written under `/tmp` and cleanup commands |
| `lint_invocations`, `lint_errors` | Commands invoking shellcheck/ruff/mypy/flake8/pyright and whether they failed |
| `test_invocations`, `test_errors` | Commands invoking unittest/pytest and whether they failed |

Primary decision objectives: maximize `success`, then minimize
`tool_calls` and `model_requests` on successful runs, `cost per success`, and
`wall time per success`. The analyzer reports a Pareto frontier rather than
hiding the trade-off in one weighted score.

### Why these settings matter

DeepSeek Flash (`deepseek/deepseek-flash`, 1M context, effort ladder
`low/high/max`) runs over OMP's `openai-completions` transport and returns native
structured tool calls by default. Relevant OMP behavior:

- `tools.format` owned-dialect values (`deepseek`, etc.) and text-emitted tool
  calls are ignored/refused on DeepSeek's official API by OMP 19.8.12
  (`native-tool-calls` host policy). The experiment pins `tools.format: auto`
  (native); in-band dialect arms were dropped in 19.8.12 because they silently
  collapse to native behavior on this endpoint.
- `edit.mode` changes the edit wire contract and prompt materially: `sloppy`
  (`@@:find`/`@@:rep`), `replace` (old/new strings), `patch` (diff entries),
  `apply_patch` (`*** Begin Patch`), and `hashline` (tags + line blocks). OMP
  normally falls back from `hashline` to `replace` for DeepSeek unless
  `PI_STRICT_EDIT_MODE=1`; the `edit_hashline_strict` variant sets that env var.
- `read.summarize.enabled` outlines files over 100 lines; `read.defaultLimit`
  is 300 lines. A large-file edit can therefore require a range read or fail.
- `edit.enforceSeenLines` rejects edits anchored on never-displayed lines.
- `bashInterceptor` redirects `cat`/`grep`/`find`/`sed -i`/file redirection to
  dedicated tools; with `core4` (`bash/edit/read/write`) only some rules apply.
- Tool surface changes prompt size and whether search goes through `glob`/`grep`
  or `bash`; `todo` adds an extra tool and possible reminder turns.
- One `@@` or magic edit call may now target only files in the same repository;
  fixture workspaces are single-root, so this only rejects out-of-workspace edits.
- `tools.intentTracing` defaults off in print mode; `intent_on` pins it on.
- `shellMinimizer` compresses verbose shell output; `readLineNumbers` changes
  read formatting. `tools.textToolCalls` and `edit.recoverInlineEdits` are
  effectively off on DeepSeek's official API under 19.8.12, which refuses
  text-emitted calls and inline edit payloads; earlier OMP versions recovered them.
- `thinking` level changes reasoning tokens, cost, latency, and likely first-pass
  edit accuracy. Note: in validation, `--thinking auto` resolved to `low` on
  these prompts; the screen keeps both as a control.

### Task suite

Twenty-three deterministic Python/shell tasks. No network, no package installs.

| Task | What it stresses | Verification |
|---|---|---|
| `fix_calc` | simple read → edit → test loop; one bug | tests pass; `test_calc.py` unchanged |
| `rename_total` | multi-file rename across implementation, callers, tests | no `compute_total` remains; `calculate_total` everywhere; tests pass |
| `large_pipeline` | ~420-line file, target near the bottom; default read limit + summaries | tests pass; `test_pipeline.py` unchanged |
| `shell_fix` | bash diagnosis + shell script edit | `bash scripts/check.sh` passes; `check.sh` and `data/` unchanged |
| `bash_report` | pure shell report path; instruction compliance | exact `errors=7 top_code=E42 warns=4`; a real `bash` call ran `aggregate.py`; no files changed |
| `add_slugify` | missing-function implementation against edge-case tests | tests pass; `test_textutil.py` unchanged |
| `hard_multifile` | larger rename across app modules, tests, and docs | no `compute_total` anywhere; `calculate_total` in all required files; tests pass |
| `hard_spec` | edge-case duration parser implementation | tests pass; `test_durations.py` unchanged |
| `bulk_fix` | same division bug in 10 modules; heavy multi-edit vs script workload | tests pass; `test_bulk_fix.py` unchanged |
| `bulk_fix_large` | same bug in 30 modules; forces many edits unless scripted | tests pass; `test_bulk_fix_large.py` unchanged |
| `config_migration` | semantic JSON migration across 24 config files | tests pass; `test_configs.py` unchanged |
| `psv_migrate` | quoted pipes/quotes, comments/headers, duplicate ids, amount conversion across 10 PSV batches | tests pass; `test_psv_migrate.py` unchanged |
| `md_links` | Markdown link rewriting with code fences, inline code, images, escaped links | tests pass; `test_md_links.py` unchanged |
| `shell_lint_report` | create `scripts/report.sh`; log summary with spaces in filenames | tests pass; `shellcheck scripts/report.sh` clean; data unchanged |
| `python_lint_report` | create `scripts/report.py`; dedupe/aggregate JSON events | tests pass; `ruff check` and `ruff format --check` clean; records unchanged |
| `shell_report_nolint` | no-lint control version of `shell_lint_report` | tests pass; `scripts/report.sh` runs correctly; no lint check |
| `python_report_nolint` | no-lint control version of `python_lint_report` | tests pass; `scripts/report.py` runs correctly; no format check |
| `hidden_psv` | PSV parser with quoted pipes, doubled quotes, BOM/CRLF, multiline quoted fields, duplicates, negative currency | visible smoke tests + independent full-fixture output check; `scripts/migrate.py` |
| `broken_py_repair` | repair pre-seeded buggy/lint-dirty `scripts/report.py` with case-insensitive/trimmed id dedupe | visible tests + hidden exact report; Ruff gate in `lint_script_style` arm |
| `broken_sh_repair` | repair pre-seeded broken `scripts/summarize.sh` (spaces in filenames, quotes) | visible tests + copied-tree extra-file recheck; strict ShellCheck gate in lint arms |
| `large_config_rewrite` | migrate 40 JSON configs including nested `routing` and `fallback_endpoints`, idempotently | visible sample tests + exact all-40 comparison + fresh-copy script rerun; `scripts/migrate_configs.py` |
| `flaky_debug` | diagnose/fix first-duplicate and numeric-id ordering bug in `app/ledger.py` | visible failing tests + hidden reconcile input sorts/dedupe/pending/immutability checks |
| `repo_navigation` | complete `summarize` in a 40-module package, export via `pkg.__all__`, accept generators, preserve integral types | visible tests + hidden direct/package/iterable/type checks |

The initial screen used four tasks (`fix_calc`, `rename_total`,
`large_pipeline`, `shell_fix`) to cover simple edit, multi-file edit,
large-file edit, and bash+edit. Those tasks saturated (all non-in-band configs
passed 8/8), so later batches added stress, script, lint/format, and repair
tasks. The full suite now has twenty-three tasks: the seventeen original tasks
plus the six Stage 0 hard tasks.

### Configurations tested

All configurations share fixed controls (see below). One variant at a time is
compared against `baseline` in the screen. `tools` baseline is
`bash, edit, read, write, glob, grep`.

| Config | Change vs baseline | Hypothesis |
|---|---|---|
| `baseline` | native format, `edit.mode=sloppy`, auto thinking, seen-lines on, summaries on, interceptor off, minimizer on, no intent tracing | reference |
| `edit_replace` | `edit.mode=replace` | simpler exact-match edits may lower edit errors/calls |
| `edit_patch` | `edit.mode=patch` | unified diff payloads may cost more tokens |
| `edit_apply_patch` | `edit.mode=apply_patch` | envelope format may batch multi-hunk edits |
| `edit_hashline_strict` | `edit.mode=hashline` + `PI_STRICT_EDIT_MODE=1` | tags/ranges may help or hurt DeepSeek |
| `read_nosummary` | `read.summarize.enabled=false` | verbatim reads cost tokens but avoid unseen-line failures |
| `seen_false` | `edit.enforceSeenLines=false` | fewer rejection retries, possibly riskier edits |
| `interceptor_on` | `bashInterceptor.enabled=true` | steers away from shell file editing/search |
| `thinking_low/high/max` | fixed effort level | higher effort may reduce calls/errors at higher cost/latency |
| `auto_effort_max` | `providers.autoThinkingMaxEffort=max` | lets auto classifier reach max |
| `temp_0_6` / `temp_0` | `temperature=0.6` / `0` (thinking unchanged) | lower sampling variance; likely inert if thinking mode ignores sampling params |
| `think_off` | `--thinking off` | removes reasoning tokens/cost; check whether tool calling still works |
| `think_off_temp_0_6` / `think_off_temp_0` | thinking off + temperature | tests temperature only where it may be active |
| `toolset_core4` | only `bash, edit, read, write` | smaller prompt; forces bash for search |
| `toolset_core7` | baseline tools + `todo` | checks whether todo tracking adds calls/turns |
| `intent_on` | `tools.intentTracing=true` | explicit per-call intent may improve discipline or cost tokens |
| `minimizer_off` | `shellMinimizer.enabled=false` | raw shell output may aid diagnosis at higher token cost |
| `linenos_on` | `readLineNumbers=true` | line numbers may help locate large-file edits |
| `prompt_discipline` | appended tool-use playbook | explicit "read before edit, batch edits, verify once" instructions |
| `tool_prefs_ugrep` | appended task-to-tool preference prompt | tells the model to use `ugrep` via bash for search; measures adherence |
| `script_batch` | appended batching prompt | encourages one bash call with loops/pipelines/scripts instead of multiple calls |
| `tool_calls_style` | prompt dedicated read/grep/edit tools only | tests multi-call tool use vs scripts |
| `shell_script_style` | prompt one actual shell script (heredoc/loop) | tests shell scripting vs tool calls |
| `python_script_style` | prompt one actual Python script (heredoc/pathlib) | tests Python scripting vs tool calls |
| `shell_tempfile_style` | prompt shell script written to `/tmp`, run with `bash /tmp/...`, removed | tests temp files vs heredocs |
| `python_tempfile_style` | prompt Python script written to `/tmp`, run with `python3 /tmp/...`, removed | tests temp files vs heredocs |
| `lint_script_style` | prompt write script file, lint with `shellcheck -x -o all`/`ruff` and format with `ruff format --check`, fix, then run; hard-task verifier enforces Ruff + strict ShellCheck | tests proactive lint/format before execution |
| `shell_lint_script_style` | prompt strict `shellcheck -x -o all` on shell scripts; hard-task verifier enforces strict ShellCheck | isolates shell lint policy |
| `plain_script_style` | prompt write script file and run it without linters/formatters | baseline for lint/format ablation |

### Controlled environment

The runner (`harness/run.py`) holds everything else fixed:

- Model pinned to `deepseek/deepseek-flash`; model fallback disabled.
- `PI_CODING_AGENT_DIR` points to an isolated experiment agent directory under the
  results folder, so the user's `~/.omp` config, roles, memory, skills, and
  session state are not read.
- Environment is reduced to `PATH`, `HOME`, locale, `DEEPSEEK_API_KEY`, and
  explicit variant env vars; ambient `PI_*`/`OMP_*` variables and other provider
  keys are removed.
- CLI: `--no-tools --tools <set>`, `--no-title`, `--no-extensions`, `--no-skills`,
  `--no-rules`, `--no-context-files`, `--no-lsp`, `--no-pty`, `--no-judge`,
  `--no-spotlight`, `--offline`, `--approval-mode yolo`, `--mode json -p`.
- Settings: compaction off, async print wake off, memory/mnemosyne/hindsight off,
  autolearn/advisor/prewalk/goal off, title/recap off, LSP off, browser/computer/
  web search/image/eval/AST tools off, cache warming off, judge/spotlight off.
- Each run has its own fixture workspace and session directory; hard timeout
  150 s and OMP `--max-cost 0.15` (exit 3 recorded as cost-cap).
- Run order is shuffled with a fixed seed to balance time-of-day tariff,
  provider latency, and cache state across configs/tasks/replicates.
- Protected-file hashes are recorded before the model runs and verified after.

### Experiment phases

1. **Pilot** — `--phase pilot`: 1 run (`baseline`, `fix_calc`). Checks harness
   plumbing and parser only. Not inferential.
2. **Screen** — `--phase screen`: 18 configs × 4 tasks × 2 reps = 144 runs on
   OMP 19.8.12 (the earlier 20-config / 160-run screen was collected on 19.8.2;
   `format_deepseek` and `textcalls_off` were removed after 19.8.12 made both
   arms no-ops on DeepSeek's official endpoint).
   One-factor-at-a-time comparison against baseline. Purpose: rank factor
   directions and find failure modes, not prove small differences.
3. **Focus** — choose the top ~3–5 factors/candidates from the screen and test
  interactions with more replicates on all twenty-three tasks. Important interactions to
   test explicitly:
   - `edit.mode` × `read.summarize.enabled` × `edit.enforceSeenLines` on
     `large_pipeline`;
   - tool surface × `bashInterceptor.enabled` (does removing `glob`/`grep` make
     the interceptor irrelevant or harmful?);
   - `thinking` level × `edit.mode` (does extra reasoning reduce edit failures?);
   - any winner vs baseline on `bash_report` and `add_slugify` to check transfer.
   Suggested command shape:
   ```bash
   python3 harness/run.py --configs baseline,<winner1>,<winner2>,<winner3> \
     --tasks all --reps 4 --out-dir results/focus --resume
   ```
   A separate `--phase temperature` block tests `baseline`, `temp_0_6`,
  `temp_0`, `think_off`, `think_off_temp_0_6`, and `think_off_temp_0` on
  `large_pipeline`, `add_slugify`, and `hard_spec` (54 runs, 3 reps).
  `--phase script_styles` compares `baseline`, `tool_calls_style`,
  `shell_script_style`, and `python_script_style` on `fix_calc`,
  `large_pipeline`, `hard_multifile`, and `bulk_fix` (48 runs, 3 reps).
  `--phase script_tempfiles` runs `shell_tempfile_style` and
  `python_tempfile_style` on the same tasks (24 runs, 3 reps); combined
  analysis is in `results/script_styles_all/`.
  `--phase complex_script_tests` compares `baseline`, `tool_calls_style`,
  `shell_script_style`, and `python_script_style` on `bulk_fix_large` and
  `config_migration` (24 runs, 3 reps).
  `--phase debug_script_tests` compares the same four configs on `psv_migrate`
  and `md_links` (24 runs, 3 reps).
  `--phase lint_script_tests` compares `baseline`, `tool_calls_style`, and
  `lint_script_style` on `shell_lint_report` and `python_lint_report`
  (18 runs, 3 reps); the tests invoke `shellcheck` and `ruff check`, plus
  `ruff format --check` for Python, on the produced script files.
  `--phase lint_ablation_nolint` compares `baseline`, `tool_calls_style`, and
  `plain_script_style` on the no-lint controls `shell_report_nolint` and
  `python_report_nolint` (18 runs, 3 reps).
  `--phase hard_calibration` runs baseline on the six failure-prone hard tasks
  (2 reps). `--phase hard_stage1` runs 7 arms (`baseline`, `tool_calls_style`,
  `plain_script_style`, `lint_script_style`, `shell_lint_script_style`,
  `toolset_core4`, `think_off`) × 6 hard tasks × 4 reps = 168 runs; hard-task
  verifiers apply config-aware lint gates (`lint_script_style`: Ruff+format on
  Python and strict ShellCheck on shell; `shell_lint_script_style`: strict
  ShellCheck only).
4. **Confirm** — on fresh replicates not used to pick the winner (and optionally
  a held-out variant of one task), compare finalists to baseline on all twenty-three
  tasks with 5+ reps. Choose the Pareto candidate that keeps success rate at
  least baseline's and minimizes calls/cost/time. Do not pick a configuration
  for a sub-1-call or sub-cent difference without confirmation.

Rough resource estimate from validation runs: ~5–8 s wall per task run and
~$0.0005–$0.0015 reported per run (peak-normalized ~2× reported at off-peak).
The 160-run screen is roughly 15–25 minutes and well under $1 in model cost;
focus/confirmation figures depend on how many finalists are carried forward.

### Analysis and interpretation

`python3 harness/analyze.py <results-dir-or-runs.jsonl>` writes:

- `report.md` — summary table, Pareto frontier, paired comparison vs baseline;
- `summary.csv` / `summary.json`;
- `by_task.csv` — config × task success and median calls/cost/wall;
- `pairwise.csv` — paired deltas matched on `(task, replicate)`;
- `pareto.csv` — non-dominated configurations.

Statistical notes:

- Success rates use Wilson 95% intervals; call/cost/wall summaries use medians
  and IQR (and means where useful). Paired comparisons use same-task/same-rep
  differences to control task difficulty.
- Cost comparison should use `cost_peak_cached_usd` (fixed list rates, cache
  discount included) and `cost_peak_uncached_usd` (cache-independent work
  volume). `cost_reported_usd` is the actual bill at run time and changes with
  DeepSeek's peak/off-peak tariff and prompt-cache luck.
- Prompt cache hits across runs are expected (same system/tool prefix); the
  randomized order and uncached-normalized cost keep this from favoring a
  configuration.
- A screen result on 2 reps is screening evidence only. Final choices need
  confirmation with fresh reps. Verifier-visible failures are also saved in each
  run's `workspace/`, `stdout.jsonl`, and `stderr.txt` for diagnosis.
- Provider stalls can make a run hit `--max-time` (observed once as an
  `aborted` assistant message with `Deadline exceeded`). `aborted_runs` is
  reported separately; rerun or exclude aborted runs rather than treating them
  as task failures.

**Threats to validity handled vs open**

Handled: isolated config/profile, stripped env, fixed model and controls,
deterministic fixtures/verifiers, protected-file checks, randomized order,
per-run session/workspace, hard timeout/cost cap, no network tools, no judge or
other model roles.

Open: DeepSeek provider latency/load and peak/off-peak pricing, stochastic model
behavior, prompt-cache reuse across runs, sequential (non-parallel) execution
chosen to keep timing clean, and a synthetic task suite that may not match a
particular repository. The screen is designed to find directions; the
confirmation phase is where a choice should be trusted.

## Earlier results: OMP 19.8.2

These results predate the OMP 19.8.12 native-tool policy; they remain useful
for workflow and lint evidence.

### What separated configurations

The four screen tasks saturated: every non-in-band configuration solved 8/8.
That means the screen measured **cost and call efficiency**, not
effectiveness. `format_deepseek` was the only failure.

**Noise calibration.** `baseline` (`--thinking auto`) resolved to `low` in all
8 runs. `thinking_low` and `auto_effort_max` therefore had the same effective
thinking behavior as baseline, yet their screen medians differed:

| config | effective change | calls (median) | cost/run | wall (s) |
|---|---|---:|---:|---:|
| `baseline` | none | 4.5 | $0.00067 | 6.4 |
| `thinking_low` | none (same resolved level) | 4.0 | $0.00062 | 5.9 |
| `auto_effort_max` | none (`auto` still resolved low) | 6.0 | $0.00070 | 7.0 |

With 8 runs per config, a 1–1.5-call median shift can be noise. Treat screen
differences below that as inconclusive; focus (18 runs/config) is the firmer
evidence.

#### Clear screen effects

- **`tools.format=deepseek` is broken on this model/endpoint in this setup.**
  0/8 tasks solved. Every run made one request with zero tool calls and emitted
  malformed doubled-pipe text such as `<｜｜DSML｜｜ calls>` / `<｜｜DSML｜｜ invoke
  name="read">`, which the scanner left visible rather than dispatching. Keep
  native tool calls (`tools.format: auto`/`native`).
- **`bashInterceptor.enabled=true` costs calls and errors.** 8/8 solved, but
  median calls 7.0 vs baseline 4.5, reported cost/run $0.00078 vs $0.00067,
  wall 7.6 s vs 6.4 s, and 7 tool errors vs baseline 3. The errors are mostly
  intercepted `cat`/`grep`/`sed` commands (`bash:error`); per task it was worse
  or equal on all four tasks. Leave it off.
- **`edit.mode=patch` is expensive.** Median 6.0 calls and $0.00174 peak cost
  per success; on `rename_total` median 12.5 calls, including one 14-call /
  5-edit run. Default `sloppy`, `replace`, and `apply_patch` were not better
  than `sloppy`; keep the default.
- **`thinking=max` hurts calls/cost.** Median 7.0 calls and $0.00161 peak cost
  per success vs baseline 4.5 / $0.00135. `thinking=high` looked better in the
  screen (3.5 calls) but did not hold up in focus.
- **`tools.intentTracing=true` adds cost/latency without a call win.** Median
  6.0 calls, $0.00158 peak cost/success, 7.0 s vs baseline 4.5 / $0.00135 / 6.4 s.
  It defaults off in headless mode; leave it off.

#### Screen variants without a meaningful win

`read_nosummary`, `seen_false`, `linenos_on`, `textcalls_off`,
`toolset_core7`, `prompt_discipline`, `edit_replace`, `edit_apply_patch`, and
`edit_hashline_strict` all stayed at 8/8 with call/cost differences inside or
near the noise band above.

- `edit_hashline_strict` had one `edit:unknown_tag` error (11.1% edit error
  rate) and no call benefit.
- `textcalls_off` looked slightly cheaper, but no in-band/text calls occurred
  under native format (`inband_tool_call_ids=0`), so the setting had nothing
  to change; leave `tools.textToolCalls=true` for recovery safety.
- `toolset_core4` looked expensive in calls on screen (5.5 vs 4.5) but saved
  tokens (24,590 vs 31,026 median) and cost; it was carried into focus.

### Focus confirmation

| config | success | calls median (IQR) | peak cost/success | reported cost/run | wall median | tokens median | edit err | paired calls Δ vs baseline |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `baseline` | 18/18 | 4.0 (3.0–5.0) | $0.00111 | $0.00055 | 5.7 s | 24,350 | 6.7% | — |
| `minimizer_off` | 18/18 | 3.5 (2.2–5.8) | $0.00105 | $0.00053 | 5.5 s | 27,200 | 7.1% | 0.0 |
| `toolset_core4` | 18/18 | 4.0 (3.0–4.0) | $0.00109 | $0.00055 | 5.8 s | 21,975 | 0.0% | 0.0 |
| `thinking_high` | 18/18 | 4.0 (3.0–6.5) | $0.00119 | $0.00059 | 5.1 s | 24,762 | 21.1% | 0.0 |

Focus findings:

- **No calls difference vs baseline.** Paired calls delta is 0.0 for all three
  candidates; all succeed 18/18. Differences are mostly token/cost/error profile.
- **`thinking_high` is not a free win.** Same success and median calls, slightly
  higher cost, slightly faster wall, and **21.1% edit error rate vs 6.7%**
  (mostly `edit:parse` on `add_slugify`: `Unexpected row "@@:after"`). On
  `add_slugify`, thinking_high needed 7 calls median and produced 5 edit errors
  across 3 runs; baseline needed 5 calls and 2 errors. Prefer `auto`/`low`.
- **`minimizer_off` is a tentative call/latency saver.** Median calls 3.5 vs
  4.0, reported cost/run 4% lower, wall 0.2 s lower; wins concentrated in
  `large_pipeline` (3 vs 5 median calls) and `rename_total` (2 vs 3), with a
  loss on `shell_fix` (6 vs 5). Paired delta is 0.0, so confirm on harder
  tasks/larger sample before changing it.
- **`toolset_core4` (bash, edit, read, write) is the clearest cost/context
  saver.** Same success and median calls, ~10% fewer tokens (21,975 vs 24,350),
  slightly lower peak cost/success, 0 edit errors in 18 runs, wall +0.1 s. It
  removes `glob`/`grep`, so search falls to `bash`; acceptable if bash search is
  desired. Screen also showed lower tokens/cost for core4.
- **`edit.mode=sloppy` parse errors are real but recoverable.** DeepSeek
  occasionally emits invalid sloppy headers (`@@:after` before/with a missing
  `@@:find`) on a from-scratch function edit (`add_slugify`); all runs still
  recovered and passed. Higher thinking effort increased these errors in focus.

Focus used `baseline`, `thinking_high`, `toolset_core4`, and `minimizer_off` on
all six original tasks (72 runs, 6.9 min). One `thinking_high`/`large_pipeline`
run hit the 120 s OMP deadline after a ~116 s provider stall in reasoning; it
was rerun cleanly (5 calls, 8.4 s) and the aborted run removed. The metrics now
record `aborted_requests`/`provider_error_messages` so future stalls are
visible.

### Behavioral observations: bash vs edit

- DeepSeek uses `bash` not only to run tests, but also to inspect and sometimes
  edit files. In the screen, `baseline` solved 2 of 8 edit-task runs with zero
  `edit` calls (`edit_calls=0`) via bash; `linenos_on__shell_fix__r2` used
  `sed -i` to fix `summarize.sh` and passed. Across focus, `bash` median was
  2–3 calls and `edit` median 1.
- The `bashInterceptor` blocks these shell habits and produces `bash:error`
  retries; it increased both calls and errors. A prompt asking the model to use
  `edit` instead (`prompt_discipline`) did not reduce calls either.
- Effective edit operations in these tasks are few (typically 1 `edit` call,
  up to 4 for rename/add), so "edit mode" mattered mostly on `rename_total`
  where `patch` ballooned calls. The large-file task was solved by targeted
  `grep`/`tail` reads; `read.summarize` and `enforceSeenLines` never blocked a
  successful run.
- One provider stall occurred (thinking_high): after an assistant thinking
  delta, the stream was silent ~116 s until OMP's 120 s deadline aborted the
  turn. This is infrastructure noise, not an edit/setting failure; rerun cleanly.

### 19.8.2 synthesis and deployed configuration

Evidence base: **640 principal runs** across screen (160), focus (72),
temperature (54), script/tool style and temp-file runs (142 combined),
complex/fragile tasks (48), lint/format and no-lint controls (36), Stage 0
calibration (12), and Stage 1 hard suite (168). Additional validation, earlier
lint-only, incomplete calibration, smoke, and the saved OMP session are
excluded from the 640.

#### High-confidence findings

| Decision | Evidence | Final recommendation |
|---|---|---|
| Tool wire format | `tools.format=deepseek`: **0/8 solved**, malformed text DSML, zero tool calls | **Keep native (`auto`)** |
| Thinking level | `high`: 21.1% edit errors vs 6.7% baseline; `max`: higher calls/cost; `think_off`: worst Stage 1 cost ($0.00557 vs $0.00333/success) and a 27-call outlier | **Keep `auto`** (resolved `low`); do not set `high`/`max` or global `off` |
| `bashInterceptor` | +2.5 calls, +$0.00011/run, 7 vs 3 tool errors | **Off** |
| Edit mode | `patch`: +2 calls and higher cost; strict hashline: edit errors; sloppy parse errors recover | **`sloppy`**, `enforceSeenLines=true`, `autoRepair=false` |
| Intent tracing | Median 6 vs 4.5 calls, higher cost | **Off** |
| Read summaries / shell minimizer | Disabling summaries raised cost; disabling minimizer gave inconsistent tokens/calls | **Summaries on, minimizer on** |
| Cache warming | Experiment baseline used off; user config default idle | **`off`** |
| `toolset_core4` | ~10% fewer tokens in focus; 0 edit errors; Stage 1 near-best cost/success ($0.00303) | **Optional cost/context optimization** |
| Generic discipline prompt | Raised calls/cost | **Avoid**; use targeted script/lint instructions |

#### Script, tool, and lint policy

- **Use actual script calls for mechanical multi-file work.** Complex tasks:
  Python script **$0.00085/run, 5.7 s, 2 calls** vs direct tools **$0.00323/run,
  11.4 s, 28 calls**. Fragile parsing: Python **$0.00162, 9.4 s** vs shell
  **$0.00411, 16.6 s** (Perl-heavy shell).
- **Prefer Python for structured parsing/JSON/text logic; Bash for shell-native
  orchestration and tests.** Direct tools are still right for small,
  exploratory, or review-sensitive changes.
- **Heredocs are cheapest for ephemeral scripts; repo script files are for
  deliverables.** No-lint scripts passed behavior, but post-hoc checks found
  5/27 static defects (4 strict ShellCheck `SC2292`, 1 Ruff format).
- **When scripts are deliverables, enforce lint/format in tests**:
  `ruff check` + `ruff format --check` for Python, `shellcheck -x -o all` for
  shell. It costs roughly one extra call and $0.0001–$0.0007/run; lint runtime
  itself is ~10–20 ms. Avoid Flake8 on Python 3.14; mypy/pyright only for
  longer typed deliverables.
- **Stage 1 efficiency leaders:** `plain_script_style` ($0.00287 peak
  cost/success, 4 median calls, 10.6 s), `toolset_core4` ($0.00303, 10.5 s),
  `tool_calls_style` ($0.00297, 10.3 s); baseline $0.00333, 10.9 s.
  `lint_script_style` ($0.00402, 13.0 s) and `think_off` ($0.00557) cost more
  with no success gain.

#### Deployed OMP configuration

The recommended settings were integrated into the user-wide config at
`/home/marcin/.omp/agent/config.yml` (backup:
`config.yml.bak-before-deepseek-flash`), preserving existing roles, theme,
disabled extensions, and provider fetch settings:

```yaml
defaultThinkingLevel: auto
tools:
  format: auto
  intentTracing: false
  textToolCalls: true
edit:
  mode: sloppy
  enforceSeenLines: true
  fuzzyMatch: true
  recoverInlineEdits: true
  autoRepair:
    enabled: false
read:
  summarize:
    enabled: true
  defaultLimit: 300
readLineNumbers: false
bashInterceptor:
  enabled: false
shellMinimizer:
  enabled: true
providers:
  cacheWarming: "off"
  autoThinkingMaxEffort: xhigh
```

Project-local equivalents are `omp-deepseek-flash.yml` and the executable
`omp-deepseek-flash` launcher. Verification performed:

- Live global-config OMP run exited 0 and reported
  `thinking_level_changed: configured=auto, resolved=low`.
- Saved smoke session `results/omp_session_test/2026-12-18T19-33-50-629Z_01a28aa5-7ba5-75a8-8712-da3391747574.jsonl`
  created `mathops.py` and `test_mathops.py`; `python3 -m unittest -q` passed
  2 tests with exit 0.
- `omp config get` confirmed all new keys resolve to the values above.

#### Open evidence gap

The Stage 1 hard suite still solved **168/168**, including 24/24 lint-gated runs
per lint arm, and had zero final lint/test failures or edit errors. Therefore
the success-rate benefit of scripts and lint enforcement remains unmeasured;
the proven advantages are fewer calls/round trips, lower cost/tokens/wall time,
and cleaner deliverable scripts. The next useful experiment is tasks that
actually fail baseline (partial-state failures, stricter hidden tests, or
real-repo work), with more replicates and paired confidence intervals.

### Temperature and thinking-mode pilot

A follow-up 54-run pilot (`results/temperature/analysis/report.md`) tested the
temperature question directly on `large_pipeline`, `add_slugify`, and
`hard_spec` (3 reps each; all 54 runs solved).

| config | thinking | temperature | success | calls mean (sd) | output tokens mean | reasoning tokens mean | reported cost/run | edit errors |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `baseline` | auto→low | provider default | 9/9 | 5.22 (0.83) | 709 | 119 | $0.00089 | 2 |
| `temp_0` | auto→low | 0 | 9/9 | 5.22 (1.09) | 671 | 116 | $0.00080 | 2 |
| `temp_0_6` | auto→low | 0.6 | 9/9 | 4.78 (1.64) | 671 | 165 | $0.00080 | 0 |
| `think_off` | off | provider default | 9/9 | 5.22 (1.56) | 503 | 0 | $0.00068 | 1 |
| `think_off_temp_0` | off | 0 | 9/9 | 5.11 (1.27) | 545 | 0 | $0.00072 | 0 |
| `think_off_temp_0_6` | off | 0.6 | 9/9 | 5.44 (1.24) | 630 | 0 | $0.00082 | 0 |

Interpretation:

- In the normal thinking mode, changing temperature to 0 or 0.6 gave **no
  consistent call-count or variance improvement** (temp 0.6 actually had the
  highest SD, 1.64). This is consistent with reports that DeepSeek V4 sampling
  parameters are ignored/inert in thinking mode ([example](https://www.eesel.ai/blog/how-to-use-deepseek-v4-flash-api));
  treat temperature there as unproven until verified against the provider.
- Temperature 0.6 was **not** a reliable edit-error fix: the 0 edit errors at
  0.6 are a 9-run observation vs 2 errors for baseline/temp 0, not a confirmed
  effect.
- `--thinking off` works through tool-calling turns, removes reasoning tokens
  completely, and kept 9/9 success; it reduced output tokens/cost in this
  pilot without reducing calls. This is a more interesting efficiency knob than
  temperature, but test it on harder tasks and more reps before adopting it.
- All runs still saturated at 100% success, so temperature/tool-style effects
  remain mostly calls/cost/error/variance effects on this suite; use the new
  stress tasks and 5+ reps for confirmation.

### Tool-preference prompt smoke

`tool_prefs_ugrep` appends a system-prompt preference telling DeepSeek to use
`ugrep` via bash for file-content search. A 2-run smoke on `large_pipeline` and
`rename_total` passed both tasks and followed the instruction in both:

- `large_pipeline`: `ugrep -n '' pipeline.py | head -100`, `ugrep -n 'finalize' pipeline.py`
- `rename_total`: `ugrep -rn 'compute_total' .` for search; then it edited via
  `sed -i` and verified with `ugrep -rn 'compute_total' .`

This confirms a prompt can steer tool choice, but one rep per task is not a
measured effect. Treat "tool preference prompt" as a style factor and measure
adherence rate plus calls/cost/time over multiple reps. Note that OMP's
embedded shell provides `grep`, `rg`, `sed`, `sd`, etc. as in-process utilities
ahead of `PATH`; an explicit `ugrep` command resolves `/usr/bin/ugrep`, while
shell aliases for `grep` will not override OMP's builtin.

### Script/compound-bash pilot

Current accounting: one `bash` call containing a loop, pipeline, or script is
still **one requested tool call** and **one model request**. Internal commands
are not separate calls; local execution is not billed, only wall time and the
tokens in the command text and returned output. `bash_wall_ms` measures the whole
command; `bash_command_chars/lines`, `bash_compound_calls`,
`bash_loop_calls`, `bash_heredoc_calls`, `bash_inline_python_calls`, and
`bash_output_chars` now make script style visible in future runs.

An 18-run pilot (`results/script_style/`, 3 tasks × 3 reps × 2 configs) compared
the normal baseline with a prompt encouraging batched shell/Python commands:

| config | success | calls median | requests median | tokens median | reported cost/run | wall median | model time median | bash wall median | command chars mean | compound calls mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `baseline` | 9/9 | 7.0 | 5.0 | 35,913 | $0.00093 | 10.0 s | 8.01 s | 138 ms | 109 | 1.2 |
| `script_batch` | 9/9 | 2.0 | 3.0 | 19,007 | $0.00064 | 6.7 s | 4.92 s | 140 ms | 247 | 2.1 |

Paired deltas vs baseline: calls **−2.0**, cost **−$0.00058/run**, wall
**−3.1 s/run**; success 0 difference. The model followed the batching prompt
mostly with chained `&&`/pipes and multi-file `sed -i`/`sd`, not Python heredoc
scripts: `bash_heredoc_calls` and `bash_inline_python_calls` were 0 in both arms,
and `bash_loop_calls` was 0. Bash execution time stayed ~140 ms; the gain came
from cutting model round trips (8.0 s → 4.9 s model time), while command text
grew (109 → 247 chars) but tokens fell as the conversation shortened.

Caveat: this is a 9-pair pilot on three tasks, and the prompt also shifted some
edits from `edit` to bash (`edit_calls` 1.1 → 0.4 mean). It supports the
prediction that batching reduces round trips and cost, but a true
script-based Python task and more reps are needed to separate prompt adherence
from task effects.

### Actual shell/Python scripts vs direct tool calls

A 48-run experiment (`results/script_styles/analysis/report.md`: 4 configs × 4
tasks × 3 reps) tested actual scripts against dedicated tool calls. Tasks:
`fix_calc`, `large_pipeline`, `hard_multifile`, and the new `bulk_fix` (10
modules with the same division bug). **All 48 runs passed verification.**

| style | success | calls median | requests median | tokens median | reported cost/run | wall median | command chars mean | command lines mean | bash wall median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `python_script_style` | 12/12 | 2.0 | 3.0 | 18,955 | $0.00072 | 6.9 s | 787 | 24 | 180 ms |
| `shell_script_style` | 12/12 | 2.0 | 3.0 | 19,738 | $0.00075 | **6.7 s** | 437 | 16 | 145 ms |
| `baseline` (mixed) | 12/12 | 4.0 | 5.0 | 33,260 | $0.00087 | 8.8 s | 138 | 2 | 135 ms |
| `tool_calls_style` | 12/12 | 9.5 | 5.0 | 34,572 | $0.00095 | 9.0 s | 38 | 1 | 120 ms |

Paired deltas vs baseline (12 pairs): shell scripts calls **−2.0**, cost
**−$0.00024/run**, wall **−1.9 s/run**; Python scripts calls **−2.0**, cost
**−$0.00030/run**, wall **−1.4 s/run**; `tool_calls_style` calls **+4.0**, cost
**+$0.00016/run**, wall **+0.3 s/run**. Success was 12/12 in every arm.

Adherence and behavior:

 - **Actual scripts were used.** `shell_script_style` used `bash -s <<'SH'` with
  a loop in every run (`bash_heredoc_calls` mean 1.2, loop mean 1.0; edit
  calls 0). `python_script_style` used `python3 - <<'PY'` with pathlib/re and
  subprocess in every run (`bash_inline_python_calls` mean 1.2, heredoc mean
  1.2; edit calls 0). No temp script files were left in workspaces. The
  prompts in that batch allowed an equivalent `/tmp` script, but every script
  run chose a heredoc; the separate temp-file follow-up is below.
- **Shell vs Python was close.** Shell commands were shorter and slightly
  faster in wall time (6.7 vs 6.9 s; 145 vs 180 ms bash) and used fewer command
  chars/lines. Python had slightly lower median tokens/cost; the difference is
  within this small pilot, not a clear winner.
- **The win came from fewer model round trips and shorter context.** Model
  duration median fell from ~7.0 s (baseline) to ~5.0–5.3 s (scripts); local
  bash execution stayed under 200 ms. Scripts also reduced tokens by ~40–43%.
- **`tool_calls_style` is not just "more calls".** The model often issued many
  parallel read/edit calls within one assistant response (`bulk_fix`: 10 edit
  calls; `hard_multifile`: up to 17 calls), so requests stayed ~5. It was the
  most transparent style but worst on calls, cost, and wall time here.
 - **Caveat:** 12 observations per config, synthetic deterministic tasks, still
   100% success. Scripts reduce overhead on mechanical multi-file work; real
   repos with uncertain changes, debugging, or review needs may favor direct
   tool calls. Also, prompt adherence was strong partly because the prompts
   explicitly asked for heredoc scripts; without that, `baseline` mostly used
   mixed chained shell commands (the earlier `script_batch` pilot) rather than
   Python/shell script files.
#### Temp-file follow-up: shell/Python `/tmp` scripts vs heredocs

A 24-run follow-up (`results/script_tempfiles/`: 2 configs × 4 tasks × 3 reps)
added `shell_tempfile_style` and `python_tempfile_style`. Combined analysis of
all six styles (72 runs, `results/script_styles_all/analysis/report.md`) gives:

| style | success | calls median | requests median | tokens median | reported cost/run | peak cost/success | wall median |
|---|---:|---:|---:|---:|---:|---:|---:|
| `python_script_style` (heredoc) | 12/12 | 2.0 | 3.0 | 18,955 | $0.00072 | $0.00144 | 6.9 s |
| `shell_script_style` (heredoc) | 12/12 | 2.0 | 3.0 | 19,738 | $0.00075 | $0.00150 | 6.7 s |
| `shell_tempfile_style` | 12/12 | 2.0 | 3.0 | 19,912 | $0.00093 | $0.00186 | **6.1 s** |
| `python_tempfile_style` | 12/12 | 3.0 | 3.5 | 22,383 | $0.00084 | $0.00169 | **5.7 s** |
| `baseline` (mixed) | 12/12 | 4.0 | 5.0 | 33,260 | $0.00087 | $0.00174 | 8.8 s |
| `tool_calls_style` | 12/12 | 9.5 | 5.0 | 34,572 | $0.00095 | $0.00190 | 9.0 s |

Paired deltas vs baseline: `shell_tempfile_style` calls −2.0, cost **+$0.00013/run**,
wall −2.6 s/run; `python_tempfile_style` calls −2.0, cost −$0.00005/run, wall
−3.0 s/run. Both heredoc arms were cheaper (cost −$0.00024 to −$0.00030/run)
with similar wall gains.

Adherence and interpretation:

- **Actual temp files were used and cleaned up**: every tempfile run wrote
  `/tmp/omp_fix.sh` or `/tmp/omp_task.py`, ran it with `bash`/`python3`, and
  removed it (`bash_temp_script_calls` 1.0–1.1 mean; cleanup 1.0–1.1 mean; no
  repo extras or `/tmp/omp_*` files left; edit/write calls 0).
- **Temp files were not cheaper here, despite faster wall medians**: command
  text grew (shell 437 → 710 chars; Python 787 → 835), and the model made extra
  discovery calls on some `large_pipeline`/`hard_multifile` runs (e.g. shell
  tempfile `hard_multifile` 2 calls vs 1 for heredoc; Python tempfile 3 vs 1).
  That drove higher tokens/cost in this small sample; file creation/execution
  overhead itself was negligible (bash wall 133–168 ms).
- **Caveat:** the tempfile arms ran in a separate batch after the heredoc/direct
  arms; within-batch randomization was used, but provider/load variance and
  n=12 per arm mean small wall/cost orderings are not decisive. All 72 runs
  passed, so a larger randomized all-six batch on harder tasks is needed to
  settle whether temp file vs heredoc matters beyond prompt/task noise.

Practical rule:

- **Python script** for logic-heavy transforms: multi-file parsing, conditional
  replacements, validation, walking trees, and running verification.
- **Shell script or pipeline** for straightforward mechanical work: `sed`/`rg`
  loops, file checks, and test runs; keep the output compact.
- **Direct tools** for small changes or work needing inspection/review between
  steps. Many direct calls can run in parallel within one assistant response,
  but here they still cost more calls, tokens, and wall time.
- Avoid giant opaque pipelines/scripts when changes are risky or poorly
  understood: shell arm output averaged ~3.6k chars vs ~0.5k for direct tools,
  and debugging a failed script costs another model round trip.

### Complex tasks where scripts should help

A 24-run experiment (`results/complex_script_tests/`: 4 configs × 2 tasks × 3
reps) used two larger tasks:

- `bulk_fix_large`: 30 modules with the same division bug.
- `config_migration`: 24 JSON files needing a semantic schema migration
  (rename key, add version, convert strings to booleans, drop a field, preserve
  the rest).

All 24 runs passed verification.

| config | success | calls median | requests median | tokens median | reported cost/run | peak cost/success | wall median |
|---|---:|---:|---:|---:|---:|---:|---:|
| `python_script_style` | 6/6 | **2.0** | **3.0** | **19,016** | **$0.00085** | **$0.00170** | 5.7 s |
| `shell_script_style` | 6/6 | 2.5 | 3.5 | 25,166 | $0.00091 | $0.00182 | **5.4 s** |
| `baseline` (mixed) | 6/6 | 3.5 | 4.5 | 35,371 | $0.00211 | $0.00422 | 7.5 s |
| `tool_calls_style` | 6/6 | 28.0 | 5.0 | 47,360 | $0.00323 | $0.00647 | 11.4 s |

Paired deltas vs baseline: Python script calls −1.5, cost **−$0.00252/run**,
wall −3.4 s/run; shell script calls −1.0, cost **−$0.00240/run**, wall
−2.9 s/run; `tool_calls_style` calls **+24.5**, cost **+$0.00225/run**, wall
+2.7 s/run. Tool-call cost was ~3.6–3.8× the script arms.

Behavior:

- `tool_calls_style` mostly followed the prompt with large edit batches:
  `bulk_fix_large` used 30 `edit` calls in 2/3 runs (33–36 total calls), and
  `config_migration` used 24 edits or 25 reads plus edits (27–28 calls). Model
  requests stayed around 5 because calls were batched in one/few responses, but
  the long tool-call history inflated tokens and cost; wall time also rose.
- Script arms used 1–4 calls and 2–5 requests; edit/read/write calls were zero.
  Python heredocs handled the JSON migration directly; shell heredocs used
  loops (and `jq`/`sed` style transforms) for both tasks. The 30-file/24-config
  scale made the script advantage much larger than on the earlier 10-file task.
- There were 0 tool errors in the script arms; all checks focused on success,
  which remained 100% even for `tool_calls_style` (it solved the tasks, just at
  much higher cost).

Caveat: 2 tasks, 3 reps, and still 100% success. These tasks show clear
efficiency advantages for scripts under large mechanical workloads; harder
debug/repair tasks are still needed to compare robustness.

### Fragile parsing/rewriting tasks where scripts need care

A 24-run experiment (`results/debug_script_tests/`: 4 configs × 2 tasks × 3
reps) added tasks designed to break naive one-shot scripts:

- `psv_migrate`: 10 pipe-separated batches with comments, headers, quoted fields
  containing pipes and doubled quotes, empty fields, whitespace, duplicate ids
  (last wins), and amount-to-cents conversion (`$1,200.50` → `120050`).
- `md_links`: rewrite the old docs URL prefix only in real Markdown links and
  reference definitions across 12 pages, preserving titles while leaving bare
  URLs, images, escaped links, inline code, and ```/~~~ fenced blocks unchanged.

All 24 runs passed verification.

| config | success | calls median | requests median | tokens median | reported cost/run | peak cost/success | wall median |
|---|---:|---:|---:|---:|---:|---:|---:|
| `python_script_style` | 6/6 | 2.5 | 3.5 | **29,516** | **$0.00162** | **$0.00325** | **9.4 s** |
| `baseline` (mixed) | 6/6 | 4.5 | 5.0 | 48,242 | $0.00206 | $0.00412 | 10.0 s |
| `tool_calls_style` | 6/6 | 14.5 | 5.0 | 55,159 | $0.00356 | $0.00712 | 14.5 s |
| `shell_script_style` | 6/6 | 3.5 | 4.0 | 38,577 | $0.00411 | $0.00821 | 16.6 s |

Paired deltas vs baseline: `python_script_style` calls −2.0, cost −$0.00087/run,
wall −1.6 s/run; `shell_script_style` calls −0.5, cost **+$0.00409/run**, wall
**+12.0 s/run** (drag from outliers); `tool_calls_style` calls +10.0, cost
+$0.00301/run, wall +4.3 s/run.

What happened:

- **Python scripts handled the fragile edge cases best.** Command text averaged
  2,357 chars; they often inspected the fixture/test first, then wrote a
  careful state-machine/CSV script. Cost/run was $0.00162 with 0 edit/read/write
  calls, and no final failures.
- **Shell scripts became the slowest/expensive arm.** Shell command text
  averaged 3,942 chars and included embedded `perl` programs inside bash
  heredocs to handle quoting/fence rules. One `md_links` run used 14 reads plus
  a ~5.5k-char script and took 50.8 s / $0.00924; one `psv_migrate` shell run
  took 26.6 s / $0.00496. That drove shell mean wall to 22.6 s (median 16.6 s)
  and peak cost/success to $0.00821. Shell had 0 final failures but paid a big
  reasoning/complexity tax.
- **Direct tool calls stayed expensive:** 12 `edit` calls per `md_links` run
  and huge `write` payloads for `out/records.jsonl`; 55k tokens and $0.00356
  per run despite solving everything cleanly.
- **One actual failed-command recovery:** `baseline` on `md_links` r3 issued a
  malformed Perl one-liner (exit 1), then recovered by editing two files and
  re-running tests; r1 also had an `fd: not found` inspection error (exit 2).
  These recovered successfully and contributed to baseline's extra rounds.
- **Important caveat:** no script-arm run failed final verification. Because
  the test files visibly encoded the expected behavior, the model could read
  the tests/fixtures first and often write a correct one-shot script; the
  effort appeared as longer reasoning/wall/cost (especially for shell), not as
  visible failed-script/repair loops. To force more failure-repair cycles, use
  partially hidden tests or provide a broken existing script that must be
  diagnosed instead of an inspectable reference fixture.

### Script files with shellcheck/ruff lint and format checks

An 18-run experiment (`results/lint_format_tests/`: 3 configs × 2 tasks × 3
reps) used tasks whose deliverable is a script file, run with `bash
scripts/report.sh` or `python3 scripts/report.py`, and whose tests lint/format
the file before behavior checks:

- `shell_lint_report`: log aggregation over `data/*.log` with spaces in
  filenames and blank lines; tests require `shellcheck scripts/report.sh` exit
  0 and exact report output.
- `python_lint_report`: JSON event aggregation/deduplication over
  `records/*.json`; tests require `ruff check scripts/report.py` exit 0,
  `ruff format --check scripts/report.py` exit 0, and exact JSON output.

All 18 runs passed verification; `ruff 0.17.8` and `shellcheck 0.11.0` were
available in the environment. (The earlier lint-only 18-run batch in
`results/lint_script_tests/` also passed 18/18.)

| config | success | calls median | requests median | tokens median | cost/run | peak cost/success | wall median |
|---|---:|---:|---:|---:|---:|---:|---:|
| `baseline` | 6/6 | 3.0 | 4.0 | 27,236 | $0.00101 | $0.00201 | 7.6 s |
| `lint_script_style` | 6/6 | 4.0 | 4.5 | 31,336 | $0.00102 | $0.00204 | 8.3 s |
| `tool_calls_style` | 6/6 | 4.5 | 5.0 | 34,128 | $0.00105 | $0.00211 | 7.4 s |

Paired vs baseline: `lint_script_style` calls +0.5, cost +$0.00003/run, wall
+0.2 s/run; `tool_calls_style` calls +0.5, cost +$0.00009/run, wall +0.2 s/run.
All three configs used `write` to create the script file (plus one `edit` in
`lint_script_style`); differences in cost/wall are small and noisy in this
batch.

Lint/format behavior:

- **Every run's lint and format check passed**: `lint_errors` and `test_errors`
  were 0. Explicit lint/format commands ran in most runs; the remaining runs
  relied on the test suite, which also enforces both.
- **Formatter was actually exercised**: one baseline Python run ran
  `ruff format scripts/report.py` before checking; the `lint_script_style`
  Python runs executed `ruff check` and `ruff format --check` before running or
  testing the script. All model scripts passed both checks first try.
- **No lint/format findings occurred in the model-written scripts.** In earlier
  self-testing, ruff's import-order rule (`I001`) fired on an unsorted import
  block and `ruff format --check` could detect formatting, confirming both
  gates are active.
- **Lint/format execution cost is negligible**: bash wall time averaged
  233–270 ms vs ~6 s mean model time. Differences between configs were
  dominated by model/token variance, not linter/formatter runtime.
- **Observation limit:** these tasks were still solved cleanly first try, so
  this run verifies the lint+format workflow and its cost, not a
  lint-finding repair loop. Harder scripts, stricter ruff selectors, or a
  pre-seeded script with known lint/format violations would be needed to
  measure bug-catch effectiveness.

### Lint/format vs no-lint ablation

An 18-run control (`results/lint_ablation_nolint/`: 3 configs × 2 tasks × 3
reps) used behavior-only versions of the same report tasks:
`shell_report_nolint` and `python_report_nolint` run the scripts and compare
output but do **not** invoke `shellcheck`, `ruff check`, or `ruff format
--check`. All 18 behavior checks passed, just like the enforced batch.

| arm | success | calls median | requests median | tokens median | cost/run | peak cost/success | wall median |
|---|---:|---:|---:|---:|---:|---:|---:|
| no-lint `plain_script_style` | 6/6 | 3.0 | 4.0 | 27,428 | $0.00088 | $0.00176 | 7.6 s |
| lint+format `lint_script_style` | 6/6 | 4.0 | 4.5 | 31,336 | $0.00102 | $0.00204 | 8.3 s |
| no-lint `tool_calls_style` | 6/6 | 3.0 | 4.0 | 28,637 | $0.00089 | $0.00178 | 7.8 s |
| lint+format `tool_calls_style` | 6/6 | 4.5 | 5.0 | 34,128 | $0.00105 | $0.00211 | 7.4 s |
| no-lint `baseline` | 6/6 | 3.5 | 4.0 | 28,500 | $0.00094 | $0.00188 | 10.2 s |
| lint+format `baseline` | 6/6 | 3.0 | 4.0 | 27,236 | $0.00101 | $0.00201 | 7.6 s |

Comparison, with the caveat that the two task batches ran separately and small
n makes wall/token differences noisy:

- **Behavior success was identical** (6/6 in every arm): the no-lint scripts
  still worked on these tasks.
- **Enforced lint/format added roughly one call and ~15–18% tokens/cost** for
  the script-style arms: `plain_script_style` → `lint_script_style` +1.0 call,
  +3,908 tokens, +$0.00014/run, +$0.00028 peak/success; `tool_calls_style` +1.5
  calls, +5,491 tokens, +$0.00016/run, +$0.00033 peak/success. Baseline's
  between-batch difference was smaller and noisy.
- **No-lint scripts carried latent static defects.** Post-hoc checks on all 18
  no-lint scripts found **5 failures out of 27 checks**:
  - 4/9 shell scripts failed stricter `shellcheck -x -o all` (SC2292: prefer
    `[[ ]]` over `[ ]`); default `shellcheck` passed all 9, which is why the
    enforced task's default command did not flag them.
  - 1/9 Python scripts failed `ruff format --check` (unformatted line 26);
    `ruff check` passed all 9 Python scripts.
  - Under the enforced task's exact checks (`shellcheck` default, `ruff check`,
    `ruff format --check`), 1/9 Python scripts would have failed formatting.
- **Enforced batch had zero lint/format failures**: the lint+format run passed
  all 18 tests with `lint_errors=0`, `test_errors=0`, including format checks.
  The formatter gate is therefore the part that closed a concrete latent
  defect; default shellcheck did not catch the optional SC2292 style findings.

Interpretation: if behavior correctness is the only goal, no-lint script
execution is slightly cheaper and succeeded here. If the script is a
deliverable that must be maintainable/consistent, lint+format enforcement costs
about one extra call and ~$0.0001–0.0002/run while eliminating latent formatting
(and stricter-lint) findings. To get the stronger shell guarantees, the test
should use `shellcheck -x -o all` rather than plain `shellcheck`.

### Stage 0/1 hard-task suite and lint-gate experiment

Added six failure-prone tasks in `harness/hard_tasks_{a,b}.py`:

- `hidden_psv`: PSV parsing with quoted pipes/doubled quotes, BOM/CRLF,
  multiline quoted fields, negative/comma currency, duplicates, tags.
- `broken_py_repair`: repair a buggy, lint/format-dirty `scripts/report.py`
  with last-wins, trimmed/case-insensitive id dedupe.
- `broken_sh_repair`: repair `scripts/summarize.sh` with spaces in filenames,
  unquoted expansions, and strict ShellCheck findings.
- `large_config_rewrite`: idempotent 40-config migration across top-level,
  `routing`, and `routing.fallback_endpoints` objects.
- `flaky_debug`: fix `app/ledger.py` dedupe/numeric-id/order/pending bugs.
- `repo_navigation`: complete `pkg.summarize` with `pkg.__all__` export,
  generator/iterable support, and integral-type preservation.

`--phase hard_calibration` ran baseline twice per task. After two fixture
hardening passes and verifier fixes, final calibration
(`results/hard_calibration_v4/`) was **12/12 solved**: the synthetic tasks
still saturated even with multiline parsing, nested config migration,
lint-dirty repairs, and hidden edge checks. Earlier calibration directories
(`hard_calibration`, `_v2`, `_v3`) preserve the discovery of verifier/fixture
inconsistencies that were fixed (config visible-test mismatch, hidden-output
marker truncation, and the final `shell_lint_script_style` Python-lint scoping
bug fixed before Stage 1).

#### Stage 1 randomized batch

`--phase hard_stage1`: 7 arms × 6 hard tasks × 4 reps = **168 runs** in
`results/hard_stage1/`. Config-aware verifiers enforced lint gates only for
the lint arms: `lint_script_style` ran Ruff check+format on Python scripts
and `shellcheck -x -o all` on shell scripts; `shell_lint_script_style`
enforced strict ShellCheck only. **All 168 runs passed**; both lint arms had
`lint_gated=24/24` with `lint_ok=true`, zero edit errors, and zero final
lint/test failures. The model did invoke linters (32 lint invocations in
`lint_script_style`, 7 in `shell_lint_script_style`) and repaired transient
findings (6 lint-command errors in `lint_script_style`, 2 in
`shell_lint_script_style`).

| config | success | calls (ok, median) | requests (ok) | cost/success (peak norm) | cost/run (reported) | wall (ok, s) | tokens (ok) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `plain_script_style` | 24/24 | 4.0 | 5.0 | **$0.00287** | **$0.00143** | 10.6 | 35,954 |
| `tool_calls_style` | 24/24 | 5.0 | 5.0 | $0.00297 | $0.00148 | **10.3** | 36,608 |
| `toolset_core4` | 24/24 | 4.0 | 5.0 | $0.00303 | $0.00151 | 10.5 | 32,904 |
| `baseline` | 24/24 | 4.0 | 4.0 | $0.00333 | $0.00166 | 10.9 | 33,144 |
| `shell_lint_script_style` | 24/24 | 5.0 | 5.0 | $0.00369 | $0.00185 | 12.4 | 37,696 |
| `lint_script_style` | 24/24 | 6.0 | 6.0 | $0.00402 | $0.00201 | 13.0 | 49,522 |
| `think_off` | 24/24 | 7.0 | 5.5 | $0.00557 | $0.00278 | 11.8 | 40,796 |

Pareto frontier: `plain_script_style`, `toolset_core4`, `tool_calls_style`.
Paired vs baseline: `plain_script_style` calls Δ 0.0, cost **−$0.00046/run**,
wall **−1.4 s/run**; `toolset_core4` calls Δ 0.0, cost −$0.00030/run, wall
−0.8 s/run; `tool_calls_style` calls +1.0, cost −$0.00036/run, wall −0.8 s.
`lint_script_style` added +1.0 call, **+$0.00069/run**, +2.5 s/run vs baseline;
`shell_lint_script_style` +1.0 call, +$0.00037/run, +1.4 s. `think_off` was
high-variance and worst on calls/cost: median 7 calls and $0.00557
cost/success, driven by `hidden_psv` runs with 6/14/27/13 calls (the 27-call
run took 88 s, 639k tokens, $0.0167); no reasoning-mode benefit survived the
harder script/repair tasks.

#### Interpretation

- **Hard-task behavior still demands harder failure injection**, not just
  edge-case breadth: the model solved every task, and lint gates found no
  final defects. Lint enforcement added calls/cost/time with no success gain
  here; on this suite `plain_script_style`/`core4` were the efficiency leaders.
- **`think_off` does not look like a safe global choice** on hard parsing and
  multi-step tasks; it produced the worst tail latency/cost despite all final
  successes.
- The stage-1 result confirms the earlier direction (script-file policy and
  smaller tool surface can lower cost) but still cannot estimate success-rate
  effects because the suite saturated. A confirmation batch needs tasks that
  actually fail baseline (e.g. stricter hidden tests, partial-state failures,
  or real-repo work) and more replicates/paired bootstrap intervals.

## Limitations and next step

Most non-in-band configurations solved the tasks at 100%, and the script and
temperature batches also saturated at 100% success. The findings above are
strongest for the clear failure/harm effects (`format_deepseek`,
`bashInterceptor`, `edit.mode=patch`, `thinking=max`) and for the efficiency
direction of scripts and fewer model round trips; success-rate effects need
harder tasks with real failure risk.

The current suite has twenty-three tasks, including the six Stage 0 hard tasks
(`hidden_psv`, `broken_py_repair`, `broken_sh_repair`,
`large_config_rewrite`, `flaky_debug`, `repo_navigation`) alongside the earlier
tasks. Stage 1 still saturated at 168/168, so a future confirmation run should
use fresh replicates, randomize all configs in one batch, and add tasks that
actually fail baseline (partial-state failures, stricter hidden tests, or
real-repo work) if failed-script repair cycles are the target. Recommended
shape:

```bash
python3 harness/run.py --configs baseline,tool_calls_style,shell_script_style,python_script_style,shell_tempfile_style,python_tempfile_style \
  --tasks all --reps 5 --out-dir results/confirm --resume
python3 harness/analyze.py results/confirm --out results/confirm/analysis
```

Use fresh replicates and the Pareto frontier (`results/confirm/analysis/report.md`);
do not select on a single pilot batch's medians alone.
