# Repeated native emulator diagnostics

No physical Android device, actual Termux/model calls, or independently reproduced real-device paired measurements. The native Android agent used a deterministic synthetic peer. These results cannot certify 20x or 1000x. All unsuccessful trials remain in the record.

## Learned routes: all three runs

24/24 tasks correct, 7/12 candidate pairs faster. All three training pairs were slower. In the third run the exact repeat and changed-marker case were slower despite fewer synthetic requests. The following totals are descriptive, not a population estimate.

| Group | Pinned 10.6 ms | Candidate ms | Baseline / candidate | Synthetic decisions |
|---|---:|---:|---:|---|
| Training | 12140.295 | 14086.909 | 0.862 | 12 / 12 |
| Warm repeat/reordered | 15797.458 | 12073.151 | 1.308 | 24 / 0 |
| All | 37250.665 | 32019.153 | 1.163 | 48 / 18 |

| CI run | Variant | Baseline ms | Candidate ms |
|---|---|---:|---:|
| 52058490775 | training | 4204.825 | 4484.761 |
| 52058490775 | repeat | 3112.591 | 1514.517 |
| 52058490775 | reordered | 2165.711 | 1521.433 |
| 52058490775 | changed_marker | 3104.805 | 2156.229 |
| 52059220042 | training | 4329.020 | 4496.621 |
| 52059220042 | repeat | 2790.029 | 1853.748 |
| 52059220042 | reordered | 1871.245 | 1211.380 |
| 52059220042 | changed_marker | 4327.891 | 1675.026 |
| 52060306625 | training | 3606.450 | 5105.527 |
| 52060306625 | repeat | 3066.659 | 3511.864 |
| 52060306625 | reordered | 2791.222 | 2460.209 |
| 52060306625 | changed_marker | 1880.215 | 2027.839 |

Raw third run: [native-route-third-run.json](route20x/results/native-route-third-run.json). Earlier two runs are retained in native-route/results. Actual native checked dispatches; no actual model inference was invoked.

## Semantic label/value scanner

First native run 52059593539: 15/16 passed, one unstable positive first scan. Second run 52060306570: 22/22 passed including 10 positive paired proofs and 12 negative cases. The later success does not explain the earlier instability. Both included real Android accessibility nodes, not a complete Jarvis task. Keep the experimental switch off by default. [Raw second run](route20x/results/native-semantic-pair-second.json).

## Exact read full task

Three observed correct candidate clean tasks at 768.621, 1134.727 and 2045.748 ms; zero synthetic decision or planner requests. The corresponding pinned baselines returned incorrect results with the deterministic peer, so no correct-task comparative ratio is valid. STOP and recorded safety checks passed in these later runs. [Raw repeat](route20x/results/native-read-repeat.json).
