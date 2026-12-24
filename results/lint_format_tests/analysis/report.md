# DeepSeek Flash x OMP tool-call experiment

Runs: **18** across **3** configurations.

## Configuration summary

| config | n | success | aborts | calls (ok, median) | calls Q1-Q3 | requests (ok) | bash/edit (ok) | cost/success (peak norm) | cost/run (reported) | wall ok (s) | tokens ok | edit err | cache |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 6 | 6/6 (100.0%) [61-100] | 0 | 3.0 | 3.0-3.8 | 4.0 | 2.5/0.0 | $0.00201 | $0.00101 | 7.6 | 27236 | 0.0% | 92.6% |
| lint_script_style | 6 | 6/6 (100.0%) [61-100] | 0 | 4.0 | 3.2-4.0 | 4.5 | 2.5/0.0 | $0.00204 | $0.00102 | 8.3 | 31336 | 0.0% | 92.9% |
| tool_calls_style | 6 | 6/6 (100.0%) [61-100] | 0 | 4.5 | 3.2-5.0 | 5.0 | 2.5/0.0 | $0.00211 | $0.00105 | 7.4 | 34128 | 0.0% | 93.3% |

Cost/success uses peak-list prices (no tariff or cache discount). Cost/run uses OMP-reported cost including cache and time-of-day pricing.

## Pareto frontier

Non-dominated on: success rate ↑, median calls on success ↓, peak-normalized cost per success ↓, median wall time on success ↓.

| config | success | calls (ok) | cost/success | wall (ok, s) |
|---|---:|---:|---:|---:|
| baseline | 6/6 (100.0%) | 3.0 | $0.00201 | 7.6 |
| tool_calls_style | 6/6 (100.0%) | 4.5 | $0.00211 | 7.4 |

## Paired comparison vs baseline

Pairs match on task and replicate; positive success delta means more solved tasks than baseline.

| config | pairs | success Δ (pp) | W/L | calls Δ (both ok) | cost Δ/run | wall Δ/run (s) |
|---|---:|---:|---:|---:|---:|---:|
| lint_script_style | 6 | +0.0 | 0/0 | 0.5 | +0.00003 | +0.2 |
| tool_calls_style | 6 | +0.0 | 0/0 | 0.5 | +0.00009 | +0.2 |

## Reading notes

- Success is verified from the workspace (tests/check/answer), never from the model's self-report.
- Calls count requested tool calls; requests count assistant model responses (a batch of parallel calls is one response).
- `cache` is the share of prompt tokens served from DeepSeek's prompt cache; compare `peak norm` cost to avoid cache-luck and peak/off-peak tariff distortion.
- Small screening samples have wide intervals. Use the frontier to choose finalists, then run more fresh replicates on all tasks.
