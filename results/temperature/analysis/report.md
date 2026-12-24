# DeepSeek Flash x OMP tool-call experiment

Runs: **54** across **6** configurations.

## Configuration summary

| config | n | success | aborts | calls (ok, median) | calls Q1-Q3 | requests (ok) | bash/edit (ok) | cost/success (peak norm) | cost/run (reported) | wall ok (s) | tokens ok | edit err | cache |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| temp_0_6 | 9 | 9/9 (100.0%) [70-100] | 0 | 4.0 | 4.0-5.0 | 5.0 | 2.0/1.0 | $0.00161 | $0.00080 | 8.5 | 30622 | 0.0% | 93.5% |
| baseline | 9 | 9/9 (100.0%) [70-100] | 0 | 5.0 | 5.0-5.0 | 5.0 | 2.0/1.0 | $0.00178 | $0.00089 | 10.1 | 33205 | 16.7% | 93.2% |
| temp_0 | 9 | 9/9 (100.0%) [70-100] | 0 | 5.0 | 5.0-5.0 | 5.0 | 1.0/1.0 | $0.00160 | $0.00080 | 9.5 | 31557 | 22.2% | 94.0% |
| think_off | 9 | 9/9 (100.0%) [70-100] | 0 | 5.0 | 4.0-5.0 | 5.0 | 2.0/1.0 | $0.00136 | $0.00068 | 9.1 | 31978 | 10.0% | 93.7% |
| think_off_temp_0 | 9 | 9/9 (100.0%) [70-100] | 0 | 5.0 | 4.0-6.0 | 5.0 | 2.0/1.0 | $0.00144 | $0.00072 | 7.5 | 32165 | 0.0% | 93.2% |
| think_off_temp_0_6 | 9 | 9/9 (100.0%) [70-100] | 0 | 5.0 | 5.0-5.0 | 5.0 | 2.0/1.0 | $0.00164 | $0.00082 | 7.7 | 32503 | 0.0% | 93.6% |

Cost/success uses peak-list prices (no tariff or cache discount). Cost/run uses OMP-reported cost including cache and time-of-day pricing.

## Pareto frontier

Non-dominated on: success rate ↑, median calls on success ↓, peak-normalized cost per success ↓, median wall time on success ↓.

| config | success | calls (ok) | cost/success | wall (ok, s) |
|---|---:|---:|---:|---:|
| temp_0_6 | 9/9 (100.0%) | 4.0 | $0.00161 | 8.5 |
| think_off | 9/9 (100.0%) | 5.0 | $0.00136 | 9.1 |
| think_off_temp_0 | 9/9 (100.0%) | 5.0 | $0.00144 | 7.5 |

## Paired comparison vs baseline

Pairs match on task and replicate; positive success delta means more solved tasks than baseline.

| config | pairs | success Δ (pp) | W/L | calls Δ (both ok) | cost Δ/run | wall Δ/run (s) |
|---|---:|---:|---:|---:|---:|---:|
| temp_0 | 9 | +0.0 | 0/0 | 0.0 | -0.00018 | -0.8 |
| temp_0_6 | 9 | +0.0 | 0/0 | -1.0 | -0.00017 | -1.0 |
| think_off | 9 | +0.0 | 0/0 | 0.0 | -0.00042 | -1.6 |
| think_off_temp_0 | 9 | +0.0 | 0/0 | 0.0 | -0.00034 | -2.8 |
| think_off_temp_0_6 | 9 | +0.0 | 0/0 | 0.0 | -0.00014 | -1.8 |

## Reading notes

- Success is verified from the workspace (tests/check/answer), never from the model's self-report.
- Calls count requested tool calls; requests count assistant model responses (a batch of parallel calls is one response).
- `cache` is the share of prompt tokens served from DeepSeek's prompt cache; compare `peak norm` cost to avoid cache-luck and peak/off-peak tariff distortion.
- Small screening samples have wide intervals. Use the frontier to choose finalists, then run more fresh replicates on all tasks.
