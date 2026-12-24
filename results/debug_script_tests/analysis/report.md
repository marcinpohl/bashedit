# DeepSeek Flash x OMP tool-call experiment

Runs: **24** across **4** configurations.

## Configuration summary

| config | n | success | aborts | calls (ok, median) | calls Q1-Q3 | requests (ok) | bash/edit (ok) | cost/success (peak norm) | cost/run (reported) | wall ok (s) | tokens ok | edit err | cache |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| python_script_style | 6 | 6/6 (100.0%) [61-100] | 0 | 2.5 | 2.0-3.0 | 3.5 | 2.5/0.0 | $0.00325 | $0.00162 | 9.4 | 29516 | 0.0% | 83.9% |
| shell_script_style | 6 | 6/6 (100.0%) [61-100] | 0 | 3.5 | 2.2-4.0 | 4.0 | 2.5/0.0 | $0.00821 | $0.00411 | 16.6 | 38577 | 0.0% | 83.9% |
| baseline | 6 | 6/6 (100.0%) [61-100] | 0 | 4.5 | 3.2-5.0 | 5.0 | 3.5/0.0 | $0.00412 | $0.00206 | 10.0 | 48242 | 0.0% | 85.6% |
| tool_calls_style | 6 | 6/6 (100.0%) [61-100] | 0 | 14.5 | 8.0-15.8 | 5.0 | 3.0/6.0 | $0.00712 | $0.00356 | 14.5 | 55159 | 0.0% | 83.5% |

Cost/success uses peak-list prices (no tariff or cache discount). Cost/run uses OMP-reported cost including cache and time-of-day pricing.

## Pareto frontier

Non-dominated on: success rate ↑, median calls on success ↓, peak-normalized cost per success ↓, median wall time on success ↓.

| config | success | calls (ok) | cost/success | wall (ok, s) |
|---|---:|---:|---:|---:|
| python_script_style | 6/6 (100.0%) | 2.5 | $0.00325 | 9.4 |

## Paired comparison vs baseline

Pairs match on task and replicate; positive success delta means more solved tasks than baseline.

| config | pairs | success Δ (pp) | W/L | calls Δ (both ok) | cost Δ/run | wall Δ/run (s) |
|---|---:|---:|---:|---:|---:|---:|
| python_script_style | 6 | +0.0 | 0/0 | -2.0 | -0.00087 | -1.6 |
| shell_script_style | 6 | +0.0 | 0/0 | -0.5 | +0.00409 | +12.0 |
| tool_calls_style | 6 | +0.0 | 0/0 | 10.0 | +0.00301 | +4.3 |

## Reading notes

- Success is verified from the workspace (tests/check/answer), never from the model's self-report.
- Calls count requested tool calls; requests count assistant model responses (a batch of parallel calls is one response).
- `cache` is the share of prompt tokens served from DeepSeek's prompt cache; compare `peak norm` cost to avoid cache-luck and peak/off-peak tariff distortion.
- Small screening samples have wide intervals. Use the frontier to choose finalists, then run more fresh replicates on all tasks.
