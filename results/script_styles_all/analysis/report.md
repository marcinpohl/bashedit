# DeepSeek Flash x OMP tool-call experiment

Runs: **72** across **6** configurations.

## Configuration summary

| config | n | success | aborts | calls (ok, median) | calls Q1-Q3 | requests (ok) | bash/edit (ok) | cost/success (peak norm) | cost/run (reported) | wall ok (s) | tokens ok | edit err | cache |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| python_script_style | 12 | 12/12 (100.0%) [76-100] | 0 | 2.0 | 1.8-2.5 | 3.0 | 2.0/0.0 | $0.00144 | $0.00072 | 6.9 | 18955 | 0.0% | 91.7% |
| shell_script_style | 12 | 12/12 (100.0%) [76-100] | 0 | 2.0 | 1.8-2.2 | 3.0 | 2.0/0.0 | $0.00150 | $0.00075 | 6.7 | 19738 | 0.0% | 90.1% |
| shell_tempfile_style | 12 | 12/12 (100.0%) [76-100] | 0 | 2.0 | 2.0-4.0 | 3.0 | 2.0/0.0 | $0.00186 | $0.00093 | 6.1 | 19912 | 0.0% | 90.7% |
| python_tempfile_style | 12 | 12/12 (100.0%) [76-100] | 0 | 3.0 | 2.0-3.2 | 3.5 | 2.5/0.0 | $0.00169 | $0.00084 | 5.7 | 22383 | 0.0% | 91.6% |
| baseline | 12 | 12/12 (100.0%) [76-100] | 0 | 4.0 | 4.0-5.2 | 5.0 | 2.0/1.0 | $0.00174 | $0.00087 | 8.8 | 33260 | 0.0% | 92.8% |
| tool_calls_style | 12 | 12/12 (100.0%) [76-100] | 0 | 9.5 | 5.8-15.2 | 5.0 | 1.0/1.0 | $0.00190 | $0.00095 | 9.0 | 34572 | 0.0% | 92.7% |

Cost/success uses peak-list prices (no tariff or cache discount). Cost/run uses OMP-reported cost including cache and time-of-day pricing.

## Pareto frontier

Non-dominated on: success rate ↑, median calls on success ↓, peak-normalized cost per success ↓, median wall time on success ↓.

| config | success | calls (ok) | cost/success | wall (ok, s) |
|---|---:|---:|---:|---:|
| python_script_style | 12/12 (100.0%) | 2.0 | $0.00144 | 6.9 |
| shell_script_style | 12/12 (100.0%) | 2.0 | $0.00150 | 6.7 |
| shell_tempfile_style | 12/12 (100.0%) | 2.0 | $0.00186 | 6.1 |
| python_tempfile_style | 12/12 (100.0%) | 3.0 | $0.00169 | 5.7 |

## Paired comparison vs baseline

Pairs match on task and replicate; positive success delta means more solved tasks than baseline.

| config | pairs | success Δ (pp) | W/L | calls Δ (both ok) | cost Δ/run | wall Δ/run (s) |
|---|---:|---:|---:|---:|---:|---:|
| python_script_style | 12 | +0.0 | 0/0 | -2.0 | -0.00030 | -1.4 |
| python_tempfile_style | 12 | +0.0 | 0/0 | -2.0 | -0.00005 | -3.0 |
| shell_script_style | 12 | +0.0 | 0/0 | -2.0 | -0.00024 | -1.9 |
| shell_tempfile_style | 12 | +0.0 | 0/0 | -2.0 | +0.00013 | -2.6 |
| tool_calls_style | 12 | +0.0 | 0/0 | 4.0 | +0.00016 | +0.3 |

## Reading notes

- Success is verified from the workspace (tests/check/answer), never from the model's self-report.
- Calls count requested tool calls; requests count assistant model responses (a batch of parallel calls is one response).
- `cache` is the share of prompt tokens served from DeepSeek's prompt cache; compare `peak norm` cost to avoid cache-luck and peak/off-peak tariff distortion.
- Small screening samples have wide intervals. Use the frontier to choose finalists, then run more fresh replicates on all tasks.
