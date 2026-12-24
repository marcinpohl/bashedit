# DeepSeek Flash x OMP tool-call experiment

Runs: **160** across **20** configurations.

## Configuration summary

| config | n | success | aborts | calls (ok, median) | calls Q1-Q3 | requests (ok) | bash/edit (ok) | cost/success (peak norm) | cost/run (reported) | wall ok (s) | tokens ok | edit err | cache |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| thinking_high | 8 | 8/8 (100.0%) [68-100] | 0 | 3.5 | 3.0-6.2 | 4.5 | 2.5/1.0 | $0.00144 | $0.00072 | 6.0 | 28026 | 0.0% | 94.2% |
| textcalls_off | 8 | 8/8 (100.0%) [68-100] | 0 | 4.0 | 3.8-5.0 | 4.0 | 2.0/1.0 | $0.00121 | $0.00060 | 6.2 | 25216 | 0.0% | 94.7% |
| thinking_low | 8 | 8/8 (100.0%) [68-100] | 0 | 4.0 | 3.8-6.0 | 4.5 | 2.5/1.0 | $0.00124 | $0.00062 | 5.9 | 27818 | 0.0% | 94.2% |
| baseline | 8 | 8/8 (100.0%) [68-100] | 0 | 4.5 | 4.0-6.0 | 5.0 | 3.0/1.0 | $0.00135 | $0.00067 | 6.4 | 31026 | 0.0% | 94.4% |
| edit_apply_patch | 8 | 8/8 (100.0%) [68-100] | 0 | 4.5 | 3.8-6.2 | 5.0 | 2.0/1.0 | $0.00135 | $0.00068 | 6.4 | 33212 | 0.0% | 94.4% |
| edit_replace | 8 | 8/8 (100.0%) [68-100] | 0 | 4.5 | 4.0-6.0 | 4.5 | 2.0/1.0 | $0.00144 | $0.00072 | 6.3 | 28042 | 0.0% | 93.5% |
| linenos_on | 8 | 8/8 (100.0%) [68-100] | 0 | 4.5 | 4.0-5.2 | 5.0 | 3.0/1.0 | $0.00129 | $0.00065 | 6.4 | 31434 | 0.0% | 94.3% |
| read_nosummary | 8 | 8/8 (100.0%) [68-100] | 0 | 4.5 | 3.8-5.2 | 5.0 | 2.0/1.0 | $0.00145 | $0.00072 | 6.5 | 30981 | 0.0% | 93.6% |
| seen_false | 8 | 8/8 (100.0%) [68-100] | 0 | 4.5 | 4.0-6.2 | 5.0 | 2.5/1.0 | $0.00138 | $0.00069 | 7.0 | 30846 | 0.0% | 94.0% |
| edit_hashline_strict | 8 | 8/8 (100.0%) [68-100] | 0 | 5.0 | 4.8-5.5 | 5.0 | 1.0/1.0 | $0.00128 | $0.00064 | 6.8 | 32287 | 11.1% | 94.3% |
| minimizer_off | 8 | 8/8 (100.0%) [68-100] | 0 | 5.5 | 3.0-6.2 | 5.0 | 2.0/1.0 | $0.00130 | $0.00065 | 6.0 | 30776 | 0.0% | 93.7% |
| prompt_discipline | 8 | 8/8 (100.0%) [68-100] | 0 | 5.5 | 4.0-7.2 | 5.0 | 1.5/1.0 | $0.00143 | $0.00071 | 6.8 | 31864 | 0.0% | 94.0% |
| toolset_core4 | 8 | 8/8 (100.0%) [68-100] | 0 | 5.5 | 4.8-6.5 | 4.5 | 2.5/1.0 | $0.00123 | $0.00062 | 6.7 | 24590 | 0.0% | 93.6% |
| auto_effort_max | 8 | 8/8 (100.0%) [68-100] | 0 | 6.0 | 5.0-8.0 | 5.0 | 2.0/1.0 | $0.00140 | $0.00070 | 7.0 | 31416 | 0.0% | 94.0% |
| edit_patch | 8 | 8/8 (100.0%) [68-100] | 0 | 6.0 | 4.8-8.0 | 5.0 | 2.0/1.0 | $0.00174 | $0.00087 | 7.1 | 35168 | 0.0% | 94.4% |
| intent_on | 8 | 8/8 (100.0%) [68-100] | 0 | 6.0 | 3.8-6.0 | 5.0 | 2.0/1.0 | $0.00158 | $0.00079 | 7.0 | 32674 | 0.0% | 94.1% |
| toolset_core7 | 8 | 8/8 (100.0%) [68-100] | 0 | 6.0 | 4.5-7.2 | 4.5 | 2.0/1.0 | $0.00145 | $0.00073 | 6.3 | 31606 | 0.0% | 94.0% |
| interceptor_on | 8 | 8/8 (100.0%) [68-100] | 0 | 7.0 | 6.0-9.2 | 5.0 | 2.0/1.0 | $0.00157 | $0.00078 | 7.6 | 31258 | 0.0% | 94.3% |
| thinking_max | 8 | 8/8 (100.0%) [68-100] | 0 | 7.0 | 4.8-8.2 | 5.0 | 2.0/1.0 | $0.00161 | $0.00080 | 6.5 | 32464 | 0.0% | 93.8% |
| format_deepseek | 8 | 0/8 (0.0%) [0-32] | 0 | n/a | n/a-n/a | n/a | n/a/n/a | n/a | $0.00010 | n/a | n/a | 0.0% | 96.4% |

Cost/success uses peak-list prices (no tariff or cache discount). Cost/run uses OMP-reported cost including cache and time-of-day pricing.

## Pareto frontier

Non-dominated on: success rate ↑, median calls on success ↓, peak-normalized cost per success ↓, median wall time on success ↓.

| config | success | calls (ok) | cost/success | wall (ok, s) |
|---|---:|---:|---:|---:|
| thinking_high | 8/8 (100.0%) | 3.5 | $0.00144 | 6.0 |
| textcalls_off | 8/8 (100.0%) | 4.0 | $0.00121 | 6.2 |
| thinking_low | 8/8 (100.0%) | 4.0 | $0.00124 | 5.9 |

## Paired comparison vs baseline

Pairs match on task and replicate; positive success delta means more solved tasks than baseline.

| config | pairs | success Δ (pp) | W/L | calls Δ (both ok) | cost Δ/run | wall Δ/run (s) |
|---|---:|---:|---:|---:|---:|---:|
| auto_effort_max | 8 | +0.0 | 0/0 | 1.5 | +0.00005 | +0.4 |
| edit_apply_patch | 8 | +0.0 | 0/0 | 0.0 | +0.00001 | -0.4 |
| edit_hashline_strict | 8 | +0.0 | 0/0 | -0.5 | -0.00007 | -0.0 |
| edit_patch | 8 | +0.0 | 0/0 | 1.5 | +0.00040 | +0.7 |
| edit_replace | 8 | +0.0 | 0/0 | -1.0 | +0.00009 | -0.2 |
| intent_on | 8 | +0.0 | 0/0 | 0.0 | +0.00024 | +0.4 |
| interceptor_on | 8 | +0.0 | 0/0 | 2.0 | +0.00022 | +0.6 |
| linenos_on | 8 | +0.0 | 0/0 | 0.0 | -0.00005 | -0.3 |
| minimizer_off | 8 | +0.0 | 0/0 | -0.5 | -0.00005 | -0.8 |
| prompt_discipline | 8 | +0.0 | 0/0 | 0.5 | +0.00008 | +0.3 |
| read_nosummary | 8 | +0.0 | 0/0 | -0.5 | +0.00010 | -0.2 |
| seen_false | 8 | +0.0 | 0/0 | 0.0 | +0.00003 | +0.1 |
| textcalls_off | 8 | +0.0 | 0/0 | -0.5 | -0.00014 | -0.2 |
| thinking_high | 8 | +0.0 | 0/0 | -1.0 | +0.00009 | -0.3 |
| thinking_low | 8 | +0.0 | 0/0 | -1.0 | -0.00011 | -0.7 |
| thinking_max | 8 | +0.0 | 0/0 | 2.0 | +0.00026 | -0.4 |
| toolset_core4 | 8 | +0.0 | 0/0 | 1.0 | -0.00012 | -0.2 |
| toolset_core7 | 8 | +0.0 | 0/0 | 0.5 | +0.00011 | -0.1 |
| format_deepseek | 8 | -100.0 | 0/8 | n/a | -0.00115 | -4.3 |

## Reading notes

- Success is verified from the workspace (tests/check/answer), never from the model's self-report.
- Calls count requested tool calls; requests count assistant model responses (a batch of parallel calls is one response).
- `cache` is the share of prompt tokens served from DeepSeek's prompt cache; compare `peak norm` cost to avoid cache-luck and peak/off-peak tariff distortion.
- Small screening samples have wide intervals. Use the frontier to choose finalists, then run more fresh replicates on all tasks.
