# DeepSeek Flash x OMP tool-call experiment

Runs: **24** across **4** configurations.

## Configuration summary

| config | n | success | aborts | calls (ok, median) | calls Q1-Q3 | requests (ok) | bash/edit (ok) | cost/success (peak norm) | cost/run (reported) | wall ok (s) | tokens ok | edit err | cache |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| python_script_style | 6 | 6/6 (100.0%) [61-100] | 0 | 2.0 | 2.0-2.0 | 3.0 | 2.0/0.0 | $0.00170 | $0.00085 | 5.7 | 19016 | 0.0% | 89.8% |
| shell_script_style | 6 | 6/6 (100.0%) [61-100] | 0 | 2.5 | 2.0-3.0 | 3.5 | 2.5/0.0 | $0.00182 | $0.00091 | 5.4 | 25166 | 0.0% | 90.3% |
| baseline | 6 | 6/6 (100.0%) [61-100] | 0 | 3.5 | 3.0-4.0 | 4.5 | 3.0/1.0 | $0.00422 | $0.00211 | 7.5 | 35371 | 0.0% | 86.2% |
| tool_calls_style | 6 | 6/6 (100.0%) [61-100] | 0 | 28.0 | 27.2-31.8 | 5.0 | 2.0/24.0 | $0.00647 | $0.00323 | 11.4 | 47360 | 0.0% | 83.6% |

Cost/success uses peak-list prices (no tariff or cache discount). Cost/run uses OMP-reported cost including cache and time-of-day pricing.

## Pareto frontier

Non-dominated on: success rate ↑, median calls on success ↓, peak-normalized cost per success ↓, median wall time on success ↓.

| config | success | calls (ok) | cost/success | wall (ok, s) |
|---|---:|---:|---:|---:|
| python_script_style | 6/6 (100.0%) | 2.0 | $0.00170 | 5.7 |
| shell_script_style | 6/6 (100.0%) | 2.5 | $0.00182 | 5.4 |

## Paired comparison vs baseline

Pairs match on task and replicate; positive success delta means more solved tasks than baseline.

| config | pairs | success Δ (pp) | W/L | calls Δ (both ok) | cost Δ/run | wall Δ/run (s) |
|---|---:|---:|---:|---:|---:|---:|
| python_script_style | 6 | +0.0 | 0/0 | -1.5 | -0.00252 | -3.4 |
| shell_script_style | 6 | +0.0 | 0/0 | -1.0 | -0.00240 | -2.9 |
| tool_calls_style | 6 | +0.0 | 0/0 | 24.5 | +0.00225 | +2.7 |

## Reading notes

- Success is verified from the workspace (tests/check/answer), never from the model's self-report.
- Calls count requested tool calls; requests count assistant model responses (a batch of parallel calls is one response).
- `cache` is the share of prompt tokens served from DeepSeek's prompt cache; compare `peak norm` cost to avoid cache-luck and peak/off-peak tariff distortion.
- Small screening samples have wide intervals. Use the frontier to choose finalists, then run more fresh replicates on all tasks.
