# DeepSeek Flash x OMP tool-call experiment

Runs: **168** across **7** configurations.

## Configuration summary

| config | n | success | aborts | calls (ok, median) | calls Q1-Q3 | requests (ok) | bash/edit (ok) | cost/success (peak norm) | cost/run (reported) | wall ok (s) | tokens ok | edit err | cache |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 24 | 24/24 (100.0%) [86-100] | 0 | 4.0 | 3.0-5.0 | 4.0 | 3.0/0.0 | $0.00333 | $0.00166 | 10.9 | 33144 | 0.0% | 90.9% |
| plain_script_style | 24 | 24/24 (100.0%) [86-100] | 0 | 4.0 | 3.8-5.0 | 5.0 | 3.0/0.0 | $0.00287 | $0.00143 | 10.6 | 35954 | 0.0% | 91.4% |
| toolset_core4 | 24 | 24/24 (100.0%) [86-100] | 0 | 4.0 | 3.0-5.0 | 5.0 | 3.0/0.0 | $0.00303 | $0.00151 | 10.5 | 32904 | 0.0% | 89.9% |
| shell_lint_script_style | 24 | 24/24 (100.0%) [86-100] | 0 | 5.0 | 4.0-7.0 | 5.0 | 3.0/0.0 | $0.00369 | $0.00185 | 12.4 | 37696 | 0.0% | 91.7% |
| tool_calls_style | 24 | 24/24 (100.0%) [86-100] | 0 | 5.0 | 4.0-6.2 | 5.0 | 2.0/1.0 | $0.00297 | $0.00148 | 10.3 | 36608 | 0.0% | 91.3% |
| lint_script_style | 24 | 24/24 (100.0%) [86-100] | 0 | 6.0 | 4.0-6.0 | 6.0 | 3.5/0.0 | $0.00402 | $0.00201 | 13.0 | 49522 | 0.0% | 91.9% |
| think_off | 24 | 24/24 (100.0%) [86-100] | 0 | 7.0 | 5.0-9.5 | 5.5 | 3.0/0.0 | $0.00557 | $0.00278 | 11.8 | 40796 | 0.0% | 93.3% |

Cost/success uses peak-list prices (no tariff or cache discount). Cost/run uses OMP-reported cost including cache and time-of-day pricing.

## Pareto frontier

Non-dominated on: success rate ↑, median calls on success ↓, peak-normalized cost per success ↓, median wall time on success ↓.

| config | success | calls (ok) | cost/success | wall (ok, s) |
|---|---:|---:|---:|---:|
| plain_script_style | 24/24 (100.0%) | 4.0 | $0.00287 | 10.6 |
| toolset_core4 | 24/24 (100.0%) | 4.0 | $0.00303 | 10.5 |
| tool_calls_style | 24/24 (100.0%) | 5.0 | $0.00297 | 10.3 |

## Paired comparison vs baseline

Pairs match on task and replicate; positive success delta means more solved tasks than baseline.

| config | pairs | success Δ (pp) | W/L | calls Δ (both ok) | cost Δ/run | wall Δ/run (s) |
|---|---:|---:|---:|---:|---:|---:|
| lint_script_style | 24 | +0.0 | 0/0 | 1.0 | +0.00069 | +2.5 |
| plain_script_style | 24 | +0.0 | 0/0 | 0.0 | -0.00046 | -1.4 |
| shell_lint_script_style | 24 | +0.0 | 0/0 | 1.0 | +0.00037 | +1.4 |
| think_off | 24 | +0.0 | 0/0 | 3.0 | +0.00224 | +3.7 |
| tool_calls_style | 24 | +0.0 | 0/0 | 1.0 | -0.00036 | -0.8 |
| toolset_core4 | 24 | +0.0 | 0/0 | 0.0 | -0.00030 | -0.8 |

## Reading notes

- Success is verified from the workspace (tests/check/answer), never from the model's self-report.
- Calls count requested tool calls; requests count assistant model responses (a batch of parallel calls is one response).
- `cache` is the share of prompt tokens served from DeepSeek's prompt cache; compare `peak norm` cost to avoid cache-luck and peak/off-peak tariff distortion.
- Small screening samples have wide intervals. Use the frontier to choose finalists, then run more fresh replicates on all tasks.
