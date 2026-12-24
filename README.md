# DeepSeek Flash with OMP

Run DeepSeek Flash (`deepseek/deepseek-flash`) with OMP efficiently: install the
recommended settings, launch with the overlay, and follow the workflow below.
Evidence, benchmark design, and historical results live in
[`RESULTS.md`](RESULTS.md).

## Quick start

Apply the recommended settings globally with the additive installer:

```bash
./apply-deepseek-flash-config --dry-run   # preview changes vs current settings
./apply-deepseek-flash-config             # back up config.yml, then apply changes
```

It adds the recommended keys with `omp config set`, preserves every other
setting, backs up `config.yml` first, and leaves model roles untouched.
Re-validated on OMP 19.8.12 (the 384-run validation solved 384/384): **no
config key changed**; the updated recommendations are workflow-level.

Options: `--dry-run` previews without writing; `--no-backup` skips the
timestamped `config.yml` backup. The script compares each desired value with
the current effective value: unchanged settings are printed with an indent,
changed settings are marked `+` and shown as `old -> new`, and only changed
settings are written. The script respects `OMP_PROFILE` and
`PI_CODING_AGENT_DIR`. Use `./omp-deepseek-flash`, `--model`, or `/model` to
select `deepseek/deepseek-flash` as the active model.

Or start an interactive session with the recommended overlay without touching
global settings:

```bash
./omp-deepseek-flash
```

## Recommended settings

The installer and launcher apply these; no hand-editing is needed.
`omp-deepseek-flash.yml` is the source overlay.

| Setting | Use | Avoid |
|---|---|---|
| Model | `deepseek/deepseek-flash` (via `./omp-deepseek-flash`, `--model`, or `/model`) | using the installer to change model roles |
| Thinking level | `defaultThinkingLevel: auto` | fixed `high`/`max` or global `off` |
| Tool calls | native (`tools.format: auto`) | owned DeepSeek/DSML in-band dialects |
| Edit mode | `sloppy` (`enforceSeenLines: true`, `autoRepair.enabled: false`) | `patch`, `replace`, strict `hashline` |
| `bashInterceptor` | `enabled: false` | enabled |
| Read summaries | on (`read.summarize.enabled: true`) | off (`read_nosummary`) |
| Shell minimizer | on (`shellMinimizer.enabled: true`) | off (`minimizer_off`) |
| Intent tracing | off (`tools.intentTracing: false`) | on (`intent_on`) |
| Toolset | default (`bash, edit, read, write, glob, grep`) | `toolset_core4` unless tool-surface reduction is the goal |

## Using it well

- **Mechanical multi-file work: ask for one scripted call.** Use a Python
  script for the fewest model round trips (hard tasks: 3.0 vs baseline 4.0
  calls, +$0.00016/run) or a plain script for the lowest hard-task cost and
  wall time ($0.00293 vs baseline $0.00346, 8.5 s vs 11.1 s). Use a shell
  script only when the work is shell-native (+$0.00088/run, +25% vs baseline).
  Example: "make this multi-file rename in one script and run the tests."
- **Small targeted edits: use `sloppy` `edit`.** Use `@@:open path`, then
  `@@:find` literal context and `@@:rep` (one match) or `@@:repn` (all
  whole-word matches); use `@@:before`/`@@:after` for inserts. Never emit
  `@@:repn` without its `@@:find` block. Avoid `edit.mode=patch` and strict
  hashline. Example: "make this targeted fix with `@@:open` and
  `@@:find`/`@@:rep`, then run the tests."
- **Put lint/format in test gates, not unconditional prompt instructions.**
  Prompt lint instructions added calls and cost with no success gain; enforced
  lint/format checks produce cleaner deliverable scripts. Example: "write the
  script, then run the tests that lint and format it."
- **Keep `bashInterceptor` off.** When enabled, policy blocks reject compound
  `cat`/`find`/`grep` commands wholesale and force retries.
- **Keep read summaries on and use the default toolset.** The screen's
  `read_nosummary` win did not transfer to hard tasks, and `toolset_core4`
  shows no 19.8.12 cost/context win. Keep native tool calls,
  `defaultThinkingLevel: auto`, intent tracing off, and the shell minimizer on.

## What this is based on

The recommendations come from a 23-task deterministic suite. Current evidence
is 264 screen runs, 120 hard-confirmation runs, and a 138-run settings-savings
A/B on OMP 19.8.12 — 522/522 solved — so the recommendations are
efficiency-level (calls, cost, wall time), not success-rate claims. See
[Evidence at a glance](RESULTS.md#evidence-at-a-glance).

The settings-savings A/B measured the deployed 16-key bundle against OMP
19.8.12 defaults for the same keys (`stock_defaults`). Only four keys differ,
deployed vs `stock_defaults`: thinking `auto` vs `high`, intent tracing off vs
on, text tool calls on vs off, and cache warming off vs idle. The
`settings_savings` phase ran 2 configs × 23 tasks × 3 reps under the same
isolated runner and deterministic verifiers; `harness/analyze.py --baseline
stock_defaults` matched runs by `(task, replicate)` and counted savings only on
pairs where both runs succeeded, with savings defined as baseline minus
deployed (positive = saved). Both arms solved 69/69. On average per matched
pair, deployed saved 0.8 calls, 0.4 model requests, 6,801 tokens, 0.7 s wall
time, and $0.00078 peak cost; totals over all 69 pairs were 53.0 calls, 28.0
requests, 469,240 tokens, 47.9 s, and $0.05374. Savings are bundle-level and
efficiency-only; see [Settings savings](RESULTS.md#settings-savings).

## Learn more

- [Recommendations](RESULTS.md#recommendations)
- [Evidence at a glance](RESULTS.md#evidence-at-a-glance)
- [Current results: OMP 19.8.12](RESULTS.md#current-results-omp-19812)
- [Settings savings](RESULTS.md#settings-savings)
- [Benchmark design](RESULTS.md#benchmark-design)
- [Earlier results: OMP 19.8.2](RESULTS.md#earlier-results-omp-1982)

## Repository layout

```text
README.md                    setup, settings, and workflow
RESULTS.md                   recommendations, evidence, benchmark design, and historical experiments
omp-deepseek-flash.yml       recommended OMP config overlay
omp-deepseek-flash           launcher: recommended config + model + thinking auto
apply-deepseek-flash-config  additive global installer using `omp config set`
harness/experiment.py        tasks, fixtures, verifiers, configs, phases
harness/hard_common.py       shared fixture/hash/lint-gate helpers for hard tasks
harness/hard_tasks.py        aggregator for the six failure-prone hard tasks
harness/hard_tasks_a.py      hidden_psv, broken_py_repair, broken_sh_repair
harness/hard_tasks_b.py      large_config_rewrite, flaky_debug, repo_navigation
harness/run.py               isolated OMP runner, event parser, metrics writer
harness/analyze.py           aggregation, Pareto frontier, paired report
results/                     generated artifacts (safe to delete/re-run)
```
