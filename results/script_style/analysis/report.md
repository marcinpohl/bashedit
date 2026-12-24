# DeepSeek Flash x OMP tool-call experiment

Runs: **18** across **2** configurations.

## Configuration summary

| config | n | success | aborts | calls (ok, median) | calls Q1-Q3 | requests (ok) | bash/edit (ok) | cost/success (peak norm) | cost/run (reported) | wall ok (s) | tokens ok | edit err | cache |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| script_batch | 9 | 9/9 (100.0%) [70-100] | 0 | 2.0 | 2.0-6.0 | 3.0 | 2.0/0.0 | $0.00127 | $0.00064 | 6.7 | 19007 | 0.0% | 93.1% |
| baseline | 9 | 9/9 (100.0%) [70-100] | 0 | 7.0 | 5.0-9.0 | 5.0 | 2.0/1.0 | $0.00186 | $0.00093 | 10.0 | 35913 | 10.0% | 93.2% |

Cost/success uses peak-list prices (no tariff or cache discount). Cost/run uses OMP-reported cost including cache and time-of-day pricing.

## Pareto frontier

Non-dominated on: success rate ↑, median calls on success ↓, peak-normalized cost per success ↓, median wall time on success ↓.

| config | success | calls (ok) | cost/success | wall (ok, s) |
|---|---:|---:|---:|---:|
| script_batch | 9/9 (100.0%) | 2.0 | $0.00127 | 6.7 |

## Paired comparison vs baseline

Pairs match on task and replicate; positive success delta means more solved tasks than baseline.

| config | pairs | success Δ (pp) | W/L | calls Δ (both ok) | cost Δ/run | wall Δ/run (s) |
|---|---:|---:|---:|---:|---:|---:|
| script_batch | 9 | +0.0 | 0/0 | -2.0 | -0.00058 | -3.1 |

## Reading notes

- Success is verified from the workspace (tests/check/answer), never from the model's self-report.
- Calls count requested tool calls; requests count assistant model responses (a batch of parallel calls is one response).
- `cache` is the share of prompt tokens served from DeepSeek's prompt cache; compare `peak norm` cost to avoid cache-luck and peak/off-peak tariff distortion.
- Small screening samples have wide intervals. Use the frontier to choose finalists, then run more fresh replicates on all tasks.
