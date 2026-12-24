# DeepSeek Flash x OMP tool-call experiment

Runs: **18** across **3** configurations.

## Configuration summary

| config | n | success | aborts | calls (ok, median) | calls Q1-Q3 | requests (ok) | bash/edit (ok) | cost/success (peak norm) | cost/run (reported) | wall ok (s) | tokens ok | edit err | cache |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| plain_script_style | 6 | 6/6 (100.0%) [61-100] | 0 | 3.0 | 3.0-3.8 | 4.0 | 2.0/0.0 | $0.00176 | $0.00088 | 7.6 | 27428 | 0.0% | 91.6% |
| tool_calls_style | 6 | 6/6 (100.0%) [61-100] | 0 | 3.0 | 3.0-3.8 | 4.0 | 2.0/0.0 | $0.00178 | $0.00089 | 7.8 | 28637 | 0.0% | 92.1% |
| baseline | 6 | 6/6 (100.0%) [61-100] | 0 | 3.5 | 3.0-4.0 | 4.0 | 3.0/0.0 | $0.00188 | $0.00094 | 10.2 | 28500 | 0.0% | 92.4% |

Cost/success uses peak-list prices (no tariff or cache discount). Cost/run uses OMP-reported cost including cache and time-of-day pricing.

## Pareto frontier

Non-dominated on: success rate ↑, median calls on success ↓, peak-normalized cost per success ↓, median wall time on success ↓.

| config | success | calls (ok) | cost/success | wall (ok, s) |
|---|---:|---:|---:|---:|
| plain_script_style | 6/6 (100.0%) | 3.0 | $0.00176 | 7.6 |

## Paired comparison vs baseline

Pairs match on task and replicate; positive success delta means more solved tasks than baseline.

| config | pairs | success Δ (pp) | W/L | calls Δ (both ok) | cost Δ/run | wall Δ/run (s) |
|---|---:|---:|---:|---:|---:|---:|
| plain_script_style | 6 | +0.0 | 0/0 | -0.5 | -0.00012 | -2.3 |
| tool_calls_style | 6 | +0.0 | 0/0 | 0.0 | -0.00010 | -1.3 |

## Reading notes

- Success is verified from the workspace (tests/check/answer), never from the model's self-report.
- Calls count requested tool calls; requests count assistant model responses (a batch of parallel calls is one response).
- `cache` is the share of prompt tokens served from DeepSeek's prompt cache; compare `peak norm` cost to avoid cache-luck and peak/off-peak tariff distortion.
- Small screening samples have wide intervals. Use the frontier to choose finalists, then run more fresh replicates on all tasks.
