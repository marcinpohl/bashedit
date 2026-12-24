# OMP × DeepSeek Flash tool-call experiment

Design and runnable harness for measuring how OMP settings change DeepSeek Flash's
`bash` and `edit` behavior on coding tasks.

The primary question is two-dimensional:

- **Effectiveness**: how often the task is actually solved, and with how few tool
  calls / model round trips.
- **Efficiency**: cost and wall-clock time per solved task.

"Fewest calls" is kept separate from "fewest model requests": one assistant
response can batch several tool calls. Both are reported.

## What is measured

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

## Why these factors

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

## Task suite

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

## Factors and screen variants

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

## Controlled environment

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

## Phases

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

## Analysis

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

## Threats to validity handled vs open

Handled: isolated config/profile, stripped env, fixed model and controls,
deterministic fixtures/verifiers, protected-file checks, randomized order,
per-run session/workspace, hard timeout/cost cap, no network tools, no judge or
other model roles.

Open: DeepSeek provider latency/load and peak/off-peak pricing, stochastic model
behavior, prompt-cache reuse across runs, sequential (non-parallel) execution
chosen to keep timing clean, and a synthetic task suite that may not match a
particular repository. The screen is designed to find directions; the
confirmation phase is where a choice should be trusted.

## Layout

```text
README.md                  this design and run guide
RESULTS.md                 completed results, analysis, and final recommendations
omp-deepseek-flash.yml     recommended OMP config overlay
omp-deepseek-flash         launcher: recommended config + model + thinking auto
apply-deepseek-flash-config  additive global installer using `omp config set`
harness/experiment.py      tasks, fixtures, verifiers, configs, phases
harness/hard_common.py     shared fixture/hash/lint-gate helpers for hard tasks
harness/hard_tasks.py      aggregator for the six failure-prone hard tasks
harness/hard_tasks_a.py    hidden_psv, broken_py_repair, broken_sh_repair
harness/hard_tasks_b.py    large_config_rewrite, flaky_debug, repo_navigation
harness/run.py             isolated OMP runner, event parser, metrics writer
harness/analyze.py         aggregation, Pareto frontier, paired report
results/                   generated artifacts (safe to delete/re-run)
```

`omp-deepseek-flash` starts an interactive session with the recommended
overlay:

```bash
./omp-deepseek-flash
```

### Apply the recommended settings globally

**TL;DR:** run `./apply-deepseek-flash-config`. It adds the recommended keys
with `omp config set`, preserves every other setting, backs up `config.yml`
first, and leaves model roles untouched. Re-validated on OMP 19.8.12 (384/384
runs solved): **no config key changed**; the updated recommendations are
workflow-level (see below).

```bash
./apply-deepseek-flash-config --dry-run   # preview changes vs current settings
./apply-deepseek-flash-config             # back up config.yml, then apply changes
```

Options: `--dry-run` previews without writing; `--no-backup` skips the
timestamped `config.yml` backup. The script compares each desired value with
the current effective value: unchanged settings are printed with an indent,
changed settings are marked `+` and shown as `old -> new`, and only changed
settings are written. The script respects `OMP_PROFILE` and
`PI_CODING_AGENT_DIR`. Use `./omp-deepseek-flash`, `--model`, or `/model` to
select `deepseek/deepseek-flash` as the active model.

### Recommended workflow (OMP 19.8.12)

The 19.8.12 screen (264 runs) and hard confirmation (120 runs) both solved
100%, so these recommendations are efficiency-only, not success-rate claims.

- **Mechanical multi-file work: use one scripted call.** `python_script_style`
  minimizes calls (3.0 vs baseline 4.0 on hard tasks) but costs +$0.00016/run;
  `plain_script_style` minimizes cost and wall on hard tasks ($0.00293 vs
  baseline $0.00346, 8.5 s vs 11.1 s). Avoid `shell_script_style` unless the
  work is shell-native (+$0.00088/run, +25% vs baseline).
- **Small targeted edits: keep `edit.mode: sloppy`.** Use `@@:open` →
  `@@:find` + `@@:rep` / `@@:repn`; avoid `edit.mode=patch` and strict
  hashline. Never emit `@@:repn` without `@@:find`.
- **Settings that stay as configured:** summaries on (`read_nosummary`'s screen
  win did not transfer to hard tasks), default toolset (`toolset_core4` no
  longer shows a 19.8.12 cost/context win), native tool calls,
  `defaultThinkingLevel: auto`, intent tracing off, shell minimizer on.
- **Keep `bashInterceptor` off:** policy blocks reject compound
  `cat`/`find`/`grep` commands wholesale and force retries.
- **Lint/format belongs in test gates, not unconditional prompts:** prompt lint
  instructions added calls/cost with no success gain; enforced lint/format
  checks produce cleaner deliverable scripts.
- **Open gap:** hard tasks still saturated, so failure-repair and
  success-rate differences need tasks baseline actually fails.

## Completed runs and results

See [`RESULTS.md`](RESULTS.md) for the current **OMP 19.8.12 conclusions and
recommendations** plus the legacy 19.8.2 batches—including the original screen
(160 runs, 20 configs × 4 tasks × 2 reps), focus confirmation (72 runs), script
and lint experiments, the Stage 0/1 hard suite (180 runs), and the 19.8.2 final
synthesis. Raw data and generated reports are under `results/*/`. Results
regenerated on OMP 19.8.12 live in fresh out-dirs
(`results/omp_19_8_12_all/`: 33 configs × 4 screen tasks × 2 reps = 264 runs,
all solved, $0.392 reported cost, 29.9 min wall; analysis in
`results/omp_19_8_12_all/report.md`; and `results/hard_confirm_19_8_12/`:
5 configs × 6 hard tasks × 4 reps = 120 runs, all solved, $0.427 reported cost).
They must not be mixed with the 19.8.2 files.

Key run-status notes:

- On 19.8.2, every non-in-band config solved the initial four screen tasks;
  differences were in calls, tokens, cost, wall time, and error rates.
  `format_deepseek` failed 0/8 by emitting malformed doubled-pipe DSML as
  visible text with no tool calls. On 19.8.12 that arm is removed: the host
  policy ignores `tools.format` and refuses text calls, so it would silently
  behave like baseline.
- `--thinking auto` resolved to `low` in all runs; `auto_effort_max` therefore
  did not change effective behavior.
- The screen/focus tasks saturated at 100% success after rerunning one
  provider-stalled run. The added `hard_multifile` and `hard_spec` tasks are
  ready for the next confirmation batch.
 - Provider stalls are classified via `aborted_requests`; one run hit the
   `--max-time` deadline after a 116 s reasoning silence and was rerun, not
   counted as a task failure.
 - A 54-run temperature/thinking pilot (`results/temperature/`) ran all six
   temperature variants on `large_pipeline`, `add_slugify`, and `hard_spec`:
   all 54 runs solved. Temperature 0.6/0 did not show a consistent variance or
   call win in thinking mode; `--thinking off` worked with tool calls, removed
   reasoning tokens, and kept 9/9 success. See `RESULTS.md`.
- A 2-run smoke of `tool_prefs_ugrep` (`results/tool_prefs_smoke/`) showed the
  model following the preference and invoking `/usr/bin/ugrep` in both search
  runs while still passing verification. `ugrep` is a system binary here;
  OMP's embedded shell resolves it from `PATH`, while `grep`/`rg`/`sd` are
  OMP in-process utilities ahead of `PATH`.
 - An 18-run script-batching pilot (`results/script_style/`) compared `baseline`
   with `script_batch`: all runs solved, while batching dropped median calls
   from 7 to 2, model requests from 5 to 3, wall time from 10.0s to 6.7s, and
   reported cost/run from $0.00093 to $0.00064. The model used chained shell
   commands/pipelines rather than heredoc Python scripts. See `RESULTS.md`.
 - A 48-run script-style experiment (`results/script_styles/`) compared actual
   shell and Python scripts with direct `read`/`grep`/`edit` tools on
   `fix_calc`, `large_pipeline`, `hard_multifile`, and the new `bulk_fix` task.
   All 48 runs solved. Both script arms used 2 median calls/3 requests versus
   4/5 for baseline and 9.5/5 for `tool_calls_style`; script arms also had lower
   tokens, cost, and wall time. See `RESULTS.md`.
- A 24-run temp-file follow-up (`results/script_tempfiles/`) ran shell and
  Python scripts written to `/tmp`, executed with `bash`/`python3`, and
  removed afterward. All 12/12 per arm solved and cleaned up; combined
  72-run analysis is in `results/script_styles_all/`. Temp-file arms were
  faster in median wall time (6.1 s shell, 5.7 s Python) but were not cheaper
  overall than heredocs in this sample; extra exploration calls drove the
  difference. See `RESULTS.md`.
- A 24-run complex-task experiment (`results/complex_script_tests/`) used
  `bulk_fix_large` (30 modules) and `config_migration` (24 JSON files). All
  runs solved. `python_script_style` and `shell_script_style` used median
  2/2.5 calls, 3/3.5 requests, and 5.7/5.4 s wall; `tool_calls_style` used
  median 28 calls, 5 requests, 11.4 s wall and cost ~3.6–3.8× more. See
  `RESULTS.md`.
- A 24-run fragile/debugging experiment (`results/debug_script_tests/`) used
  `psv_migrate` (quoted pipe-separated records, duplicates, cent conversion)
  and `md_links` (rewriting links only outside fences/inline code, preserving
  images/escaped links). All runs passed; `python_script_style` was the
  cheapest/fastest overall ($0.00162/run, 9.4 s), while `shell_script_style`
  became most expensive/slowest ($0.00411/run, 16.6 s median wall) because
  parsing/rewriting needed large shell/Perl logic. See `RESULTS.md`.
- An 18-run script-file lint/format experiment (`results/lint_format_tests/`)
  used `shell_lint_report` (produce `scripts/report.sh`, checked with
  `shellcheck`) and `python_lint_report` (produce `scripts/report.py`, checked
  with `ruff check` and `ruff format --check`). All 18 passed with 0 lint/test
  errors. Baseline: 3.0 calls, $0.00101/run, 7.6 s median wall; lint prompt:
  4.0 calls, $0.00102/run, 8.3 s; tool-calls prompt: 4.5 calls, $0.00105/run,
  7.4 s. See `RESULTS.md`.
- A matching 18-run no-lint control (`results/lint_ablation_nolint/`) used
  `shell_report_nolint` and `python_report_nolint` with behavior-only tests.
  All 18 passed behavior, but post-hoc linting found 5/27 failures: 4 shell
  scripts failed stricter `shellcheck -x -o all` (SC2292; default shellcheck
  passed all 9) and 1 Python script failed `ruff format --check` (9/9 ruff
  lint clean). Enforced lint/format cost ~1 extra call and ~$0.0001–0.0002/run
  depending on arm. See `RESULTS.md`.
- Stage 0 added six failure-prone hard tasks and calibrated baseline twice per
  task (`results/hard_calibration_v4/`): **12/12 solved** after hardening
  multiline PSV parsing, recursively nested config migration, lint-dirty
  repair scripts, and generator/type-checked package requirements. The suite
  still saturated, so behavior success-rate effects remain unmeasured.
 - Stage 1 (`results/hard_stage1/`) ran 7 arms × 6 hard tasks × 4 reps = 168
   runs. **All 168 passed**, including 24/24 lint-gated runs in each lint arm;
   no edit errors and no final lint/test failures. Efficiency leaders were
   `plain_script_style` ($0.00287 peak cost/success, 10.6 s median wall),
   `toolset_core4` ($0.00303, 10.5 s), and `tool_calls_style` ($0.00297, 10.3 s);
   `lint_script_style` was most expensive/slowest of the main arms ($0.00402,
   13.0 s, 6 median calls), and `think_off` was high-variance/worst
   ($0.00557, median 7 calls). See `RESULTS.md`.
- The recommended settings were integrated into the user-wide OMP config at
  `/home/marcin/.omp/agent/config.yml` (backup:
  `config.yml.bak-before-deepseek-flash`). A saved smoke session
  (`results/omp_session_test/`) created `mathops.py` and `test_mathops.py`; both
  unit tests passed and the process exited 0. A live global-config check also
  confirmed `thinking_level_changed: configured=auto, resolved=low`. See
  `RESULTS.md` for the deployed configuration and legacy 19.8.2 synthesis.
