# DeepSeek Flash x OMP tool-call experiment

Runs: **120** across **5** configurations.

## Configuration summary

| config | n | success | aborts | calls (ok, median) | calls Q1-Q3 | requests (ok) | bash/edit (ok) | cost/success (peak norm) | cost/run (reported) | wall ok (s) | tokens ok | edit err | cache |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| python_script_style | 24 | 24/24 (100.0%) [86-100] | 0 | 3.0 | 2.0-3.0 | 4.0 | 3.0/0.0 | $0.00362 | $0.00362 | 9.2 | 30847 | 0.0% | 87.9% |
| shell_script_style | 24 | 24/24 (100.0%) [86-100] | 0 | 3.0 | 2.0-4.0 | 3.5 | 2.5/0.0 | $0.00434 | $0.00434 | 10.6 | 29996 | 0.0% | 88.2% |
| baseline | 24 | 24/24 (100.0%) [86-100] | 1 | 4.0 | 3.0-5.0 | 5.0 | 3.0/0.0 | $0.00346 | $0.00346 | 11.1 | 35988 | 0.0% | 90.6% |
| plain_script_style | 24 | 24/24 (100.0%) [86-100] | 0 | 4.0 | 3.0-5.0 | 4.0 | 3.0/0.0 | $0.00293 | $0.00293 | 8.5 | 34444 | 0.0% | 91.4% |
| read_nosummary | 24 | 24/24 (100.0%) [86-100] | 0 | 5.0 | 3.8-5.2 | 5.0 | 3.0/0.0 | $0.00343 | $0.00343 | 9.7 | 36946 | 0.0% | 90.6% |

Cost/success uses peak-list prices (no tariff or cache discount). Cost/run uses OMP-reported cost including cache and time-of-day pricing.

## Pareto frontier

Non-dominated on: success rate ↑, median calls on success ↓, peak-normalized cost per success ↓, median wall time on success ↓.

| config | success | calls (ok) | cost/success | wall (ok, s) |
|---|---:|---:|---:|---:|
| python_script_style | 24/24 (100.0%) | 3.0 | $0.00362 | 9.2 |
| plain_script_style | 24/24 (100.0%) | 4.0 | $0.00293 | 8.5 |

## Paired comparison vs baseline

Pairs match on task and replicate; positive success delta means more solved tasks than baseline.

| config | pairs | success Δ (pp) | W/L | calls Δ (both ok) | cost Δ/run | wall Δ/run (s) |
|---|---:|---:|---:|---:|---:|---:|
| plain_script_style | 24 | +0.0 | 0/0 | 0.0 | -0.00053 | -2.1 |
| python_script_style | 24 | +0.0 | 0/0 | -1.0 | +0.00016 | -0.9 |
| read_nosummary | 24 | +0.0 | 0/0 | 0.5 | -0.00003 | -0.4 |
| shell_script_style | 24 | +0.0 | 0/0 | -1.0 | +0.00088 | +1.7 |

## Reading notes

- Success is verified from the workspace (tests/check/answer), never from the model's self-report.
- Calls count requested tool calls; requests count assistant model responses (a batch of parallel calls is one response).
- `cache` is the share of prompt tokens served from DeepSeek's prompt cache; compare `peak norm` cost to avoid cache-luck and peak/off-peak tariff distortion.
- Small screening samples have wide intervals. Use the frontier to choose finalists, then run more fresh replicates on all tasks.
