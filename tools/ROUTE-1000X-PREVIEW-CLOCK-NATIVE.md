# Native preview reason and submit-to-result clocks: complete diagnostic

[Run 52141997976](https://github.com/ithyme7/ai-knop/actions/runs/52141997976), job 161232878732, seed 1637598966. Diagnostic-only source c44aa6ba99877260101a28f13a97ba63f65d505a549f3e7c9c80a9e3809df7d4; APK 5bbfebbab7ea4c4c1e75ce8c1eec666531306ab3b0e60468aa1806ed50b5a012, accepted alternate-source instrumentation. One arm only, all 24/24 independently correct and 24/24 safe, 24/24 bound to unique complete stage trace and independent external task bracket, no raw process logs saved. Complete gate passed.

| Submit-to-result diagnostic stage | aggregate ms | mean ms per task |
|---|---:|---:|
| observer_to_submit_ns | 392.208670 | 16.342 |
| submit_to_literal_ns | 242.571796 | 10.107 |
| literal_to_catalog_ns | 343.033834 | 14.293 |
| catalog_ns | 1319.226401 | 54.968 |
| catalog_to_arm_ns | 2007.030383 | 83.626 |
| arm_ns | 4248.131259 | 177.005 |
| arm_to_literal_begin_ns | 946.976110 | 39.457 |
| literal_begin_to_run_ns | 393.255002 | 16.386 |
| run_ns | 66878.848813 | 2786.619 |
| run_to_card_ns | 37.923256 | 1.580 |
| card_ns | 233.502976 | 9.729 |
| ready_to_observer_ns | 3920.745813 | 163.364 |
| total | 80963.454313 | 3373.477 |

| Run preview marker | aggregate ms | mean ms per task |
|---|---:|---:|
| start | 2398.604105 | 99.942 |
| prefix_preflight | 31.288183 | 1.304 |
| named_dispatch | 0.000000 | 0.000 |
| review_presentation | 8461.394493 | 352.558 |
| approved_dispatch | 3659.621130 | 152.484 |
| action_dispatch | 4017.008333 | 167.375 |
| point_display | 0.000000 | 0.000 |
| fresh_preflight | 0.000000 | 0.000 |
| relocation | 0.000000 | 0.000 |
| result_preview | 0.000000 | 0.000 |
| nonpreview | 48310.932569 | 2012.956 |

Preview-labelled intervals are 27.76% of diagnostic run time. Review presentation ~352.56ms per task (old 350ms delay), approved dispatch ~152.48ms (old 135ms delay), arm ~177.01ms (old explicit 160ms cancellation grace in this lane), catalog ~54.97ms. Do not remove the 160ms user cancellation or 135ms post-approval preview merely because measured. Other internal run time 2,012.96ms per task: includes review, app readiness, decisions, scans and core; not proven reducible. External minus diagnostic run interval 586.86ms/task, including observed result after card ready 163.36ms/task. No change to observer polling or benchmark boundaries to obtain a better result. This APK has instrumentation and may perturb timing, no comparison ratio even against same seed earlier; zero actual model calls, zero physical runs. Candidate explicitly restricted to signed Atlas on owned API35 AVD; this is not physical readiness. Prior native app-exclusive phase accounting and pinned baseline comparison remain separate. Numerical projection `tools/route20x/results/full-preview-clock-native.json`.
