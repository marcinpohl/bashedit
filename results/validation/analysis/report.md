# DeepSeek Flash x OMP tool-call experiment

Runs: **34** across **20** configurations.

## Configuration summary

| config | n | success | aborts | calls (ok, median) | calls Q1-Q3 | requests (ok) | bash/edit (ok) | cost/success (peak norm) | cost/run (reported) | wall ok (s) | tokens ok | edit err | cache |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| auto_effort_max | 1 | 1/1 (100.0%) [21-100] | 0 | 3.0 | 3.0-3.0 | 4.0 | 2.0/1.0 | $0.00097 | $0.00048 | 4.9 | 24220 | 0.0% | 95.1% |
| minimizer_off | 1 | 1/1 (100.0%) [21-100] | 0 | 3.0 | 3.0-3.0 | 4.0 | 2.0/1.0 | $0.00096 | $0.00048 | 5.1 | 24210 | 0.0% | 95.1% |
| thinking_low | 4 | 4/4 (100.0%) [51-100] | 0 | 3.0 | 2.5-3.8 | 4.0 | 2.0/1.0 | $0.00108 | $0.00054 | 4.5 | 24564 | 0.0% | 94.1% |
| toolset_core4 | 1 | 1/1 (100.0%) [21-100] | 0 | 3.0 | 3.0-3.0 | 4.0 | 2.0/1.0 | $0.00213 | $0.00107 | 4.8 | 21735 | 0.0% | 75.6% |
| edit_replace | 4 | 4/4 (100.0%) [51-100] | 0 | 3.5 | 2.5-4.2 | 4.0 | 1.5/1.0 | $0.00132 | $0.00066 | 4.9 | 23698 | 0.0% | 91.3% |
| baseline | 6 | 6/6 (100.0%) [61-100] | 0 | 4.0 | 4.0-5.5 | 4.5 | 1.0/1.0 | $0.00126 | $0.00063 | 5.8 | 27030 | 0.0% | 93.7% |
| edit_apply_patch | 1 | 1/1 (100.0%) [21-100] | 0 | 4.0 | 4.0-4.0 | 4.0 | 1.0/1.0 | $0.00231 | $0.00116 | 5.1 | 25231 | 0.0% | 76.1% |
| edit_hashline_strict | 1 | 1/1 (100.0%) [21-100] | 0 | 4.0 | 4.0-4.0 | 4.0 | 1.0/1.0 | $0.00153 | $0.00076 | 4.9 | 24830 | 0.0% | 86.2% |
| edit_patch | 1 | 1/1 (100.0%) [21-100] | 0 | 4.0 | 4.0-4.0 | 4.0 | 1.0/1.0 | $0.00168 | $0.00084 | 5.5 | 26366 | 0.0% | 86.2% |
| interceptor_on | 1 | 1/1 (100.0%) [21-100] | 0 | 4.0 | 4.0-4.0 | 4.0 | 1.0/1.0 | $0.00072 | $0.00036 | 5.5 | 23488 | 0.0% | 95.8% |
| read_nosummary | 1 | 1/1 (100.0%) [21-100] | 0 | 4.0 | 4.0-4.0 | 4.0 | 3.0/1.0 | $0.00129 | $0.00064 | 5.9 | 24798 | 0.0% | 94.2% |
| seen_false | 1 | 1/1 (100.0%) [21-100] | 0 | 4.0 | 4.0-4.0 | 4.0 | 1.0/1.0 | $0.00079 | $0.00039 | 4.7 | 23627 | 0.0% | 96.1% |
| textcalls_off | 1 | 1/1 (100.0%) [21-100] | 0 | 4.0 | 4.0-4.0 | 4.0 | 1.0/1.0 | $0.00071 | $0.00036 | 5.3 | 23475 | 0.0% | 95.9% |
| thinking_high | 1 | 1/1 (100.0%) [21-100] | 0 | 4.0 | 4.0-4.0 | 4.0 | 1.0/1.0 | $0.00216 | $0.00108 | 4.3 | 23646 | 0.0% | 76.3% |
| thinking_max | 1 | 1/1 (100.0%) [21-100] | 0 | 4.0 | 4.0-4.0 | 4.0 | 1.0/1.0 | $0.00242 | $0.00121 | 4.6 | 23780 | 0.0% | 73.3% |
| linenos_on | 1 | 1/1 (100.0%) [21-100] | 0 | 5.0 | 5.0-5.0 | 4.0 | 2.0/1.0 | $0.00121 | $0.00061 | 5.1 | 24274 | 0.0% | 90.3% |
| prompt_discipline | 1 | 1/1 (100.0%) [21-100] | 0 | 5.0 | 5.0-5.0 | 4.0 | 2.0/1.0 | $0.00087 | $0.00044 | 5.1 | 24339 | 0.0% | 94.8% |
| toolset_core7 | 1 | 1/1 (100.0%) [21-100] | 0 | 5.0 | 5.0-5.0 | 4.0 | 2.0/1.0 | $0.00262 | $0.00131 | 4.9 | 27175 | 0.0% | 75.7% |
| intent_on | 1 | 1/1 (100.0%) [21-100] | 0 | 6.0 | 6.0-6.0 | 5.0 | 2.0/1.0 | $0.00271 | $0.00136 | 6.0 | 32483 | 0.0% | 80.7% |
| format_deepseek | 4 | 0/4 (0.0%) [0-49] | 0 | n/a | n/a-n/a | n/a | n/a/n/a | n/a | $0.00035 | n/a | n/a | 0.0% | 74.4% |

Cost/success uses peak-list prices (no tariff or cache discount). Cost/run uses OMP-reported cost including cache and time-of-day pricing.

## Pareto frontier

Non-dominated on: success rate ↑, median calls on success ↓, peak-normalized cost per success ↓, median wall time on success ↓.

| config | success | calls (ok) | cost/success | wall (ok, s) |
|---|---:|---:|---:|---:|
| auto_effort_max | 1/1 (100.0%) | 3.0 | $0.00097 | 4.9 |
| minimizer_off | 1/1 (100.0%) | 3.0 | $0.00096 | 5.1 |
| thinking_low | 4/4 (100.0%) | 3.0 | $0.00108 | 4.5 |
| seen_false | 1/1 (100.0%) | 4.0 | $0.00079 | 4.7 |
| textcalls_off | 1/1 (100.0%) | 4.0 | $0.00071 | 5.3 |
| thinking_high | 1/1 (100.0%) | 4.0 | $0.00216 | 4.3 |

## Paired comparison vs baseline

Pairs match on task and replicate; positive success delta means more solved tasks than baseline.

| config | pairs | success Δ (pp) | W/L | calls Δ (both ok) | cost Δ/run | wall Δ/run (s) |
|---|---:|---:|---:|---:|---:|---:|
| auto_effort_max | 1 | +0.0 | 0/0 | -1.0 | +0.00014 | -0.1 |
| edit_apply_patch | 1 | +0.0 | 0/0 | 0.0 | +0.00149 | +0.0 |
| edit_hashline_strict | 1 | +0.0 | 0/0 | 0.0 | +0.00071 | -0.1 |
| edit_patch | 1 | +0.0 | 0/0 | 0.0 | +0.00085 | +0.4 |
| edit_replace | 4 | +0.0 | 0/0 | -0.5 | +0.00004 | -0.4 |
| intent_on | 1 | +0.0 | 0/0 | 2.0 | +0.00189 | +0.9 |
| interceptor_on | 1 | +0.0 | 0/0 | 0.0 | -0.00011 | +0.4 |
| linenos_on | 1 | +0.0 | 0/0 | 1.0 | +0.00039 | +0.1 |
| minimizer_off | 1 | +0.0 | 0/0 | -1.0 | +0.00014 | +0.0 |
| prompt_discipline | 1 | +0.0 | 0/0 | 1.0 | +0.00005 | +0.0 |
| read_nosummary | 1 | +0.0 | 0/0 | 0.0 | +0.00046 | +0.8 |
| seen_false | 1 | +0.0 | 0/0 | 0.0 | -0.00003 | -0.4 |
| textcalls_off | 1 | +0.0 | 0/0 | 0.0 | -0.00011 | +0.2 |
| thinking_high | 1 | +0.0 | 0/0 | 0.0 | +0.00134 | -0.7 |
| thinking_low | 4 | +0.0 | 0/0 | -0.5 | -0.00020 | -1.2 |
| thinking_max | 1 | +0.0 | 0/0 | 0.0 | +0.00160 | -0.4 |
| toolset_core4 | 1 | +0.0 | 0/0 | -1.0 | +0.00131 | -0.2 |
| toolset_core7 | 1 | +0.0 | 0/0 | 1.0 | +0.00179 | -0.1 |
| format_deepseek | 4 | -100.0 | 0/4 | n/a | -0.00058 | -3.4 |

## Reading notes

- Success is verified from the workspace (tests/check/answer), never from the model's self-report.
- Calls count requested tool calls; requests count assistant model responses (a batch of parallel calls is one response).
- `cache` is the share of prompt tokens served from DeepSeek's prompt cache; compare `peak norm` cost to avoid cache-luck and peak/off-peak tariff distortion.
- Small screening samples have wide intervals. Use the frontier to choose finalists, then run more fresh replicates on all tasks.
