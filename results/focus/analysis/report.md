# DeepSeek Flash x OMP tool-call experiment

Runs: **72** across **4** configurations.

## Configuration summary

| config | n | success | aborts | calls (ok, median) | calls Q1-Q3 | requests (ok) | bash/edit (ok) | cost/success (peak norm) | cost/run (reported) | wall ok (s) | tokens ok | edit err | cache |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| minimizer_off | 18 | 18/18 (100.0%) [82-100] | 0 | 3.5 | 2.2-5.8 | 4.0 | 2.0/1.0 | $0.00105 | $0.00053 | 5.5 | 27200 | 7.1% | 94.2% |
| baseline | 18 | 18/18 (100.0%) [82-100] | 0 | 4.0 | 3.0-5.0 | 4.0 | 2.0/1.0 | $0.00111 | $0.00055 | 5.7 | 24350 | 6.7% | 94.5% |
| thinking_high | 18 | 18/18 (100.0%) [82-100] | 0 | 4.0 | 3.0-6.5 | 4.0 | 2.0/1.0 | $0.00119 | $0.00059 | 5.1 | 24762 | 21.1% | 94.6% |
| toolset_core4 | 18 | 18/18 (100.0%) [82-100] | 0 | 4.0 | 3.0-4.0 | 4.0 | 2.0/1.0 | $0.00109 | $0.00055 | 5.8 | 21975 | 0.0% | 93.4% |

Cost/success uses peak-list prices (no tariff or cache discount). Cost/run uses OMP-reported cost including cache and time-of-day pricing.

## Pareto frontier

Non-dominated on: success rate ↑, median calls on success ↓, peak-normalized cost per success ↓, median wall time on success ↓.

| config | success | calls (ok) | cost/success | wall (ok, s) |
|---|---:|---:|---:|---:|
| minimizer_off | 18/18 (100.0%) | 3.5 | $0.00105 | 5.5 |
| thinking_high | 18/18 (100.0%) | 4.0 | $0.00119 | 5.1 |

## Paired comparison vs baseline

Pairs match on task and replicate; positive success delta means more solved tasks than baseline.

| config | pairs | success Δ (pp) | W/L | calls Δ (both ok) | cost Δ/run | wall Δ/run (s) |
|---|---:|---:|---:|---:|---:|---:|
| minimizer_off | 18 | +0.0 | 0/0 | 0.0 | -0.00005 | -0.2 |
| thinking_high | 18 | +0.0 | 0/0 | 0.0 | +0.00008 | -0.1 |
| toolset_core4 | 18 | +0.0 | 0/0 | 0.0 | -0.00002 | +0.2 |

## Reading notes

- Success is verified from the workspace (tests/check/answer), never from the model's self-report.
- Calls count requested tool calls; requests count assistant model responses (a batch of parallel calls is one response).
- `cache` is the share of prompt tokens served from DeepSeek's prompt cache; compare `peak norm` cost to avoid cache-luck and peak/off-peak tariff distortion.
- Small screening samples have wide intervals. Use the frontier to choose finalists, then run more fresh replicates on all tasks.
