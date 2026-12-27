# Native application phase accounting: complete paired acquisition

[Run 52139436662](https://github.com/ithyme7/ai-knop/actions/runs/52139436662), job 161224655775, disclosed seed 1637598966, exact accepted experimental nav APK `def4376bb47e2bc5c3fae02db9e568fceb50b8cc075eea28a5cb77ba7272a4b7` vs alternate APK `90c92b66188b043755994a19652b8d6c2c5ffa4826e6e5e995533de6c2f7adbd`. Exact uninstrumented applications; additional peer decoding only after receiving an accepted stop. Independent observer and independent fixture journal remained unchanged. Complete 48/48 independently correct, 48/48 safe, 47/48 local terminals. All 48 reports passed binding validation; each has one stop, contiguous request sequence, action/decision count cross-check and internal interval within outer bracket. 24 matched pairs.

| Native application-exclusive phase, aggregate ms | Ref | Candidate | Ref minus candidate |
|---|---:|---:|---:|
| core | 8742 | 4952 | 3790 |
| app | 4879 | 4827 | 52 |
| scan | 3403 | 2132 | 1271 |
| image | 0 | 0 | 0 |
| decision | 3076 | 1402 | 1674 |
| review | 13319 | 13088 | 231 |
| share | 0 | 0 | 0 |
| pause | 0 | 0 | 0 |
| recovery | 0 | 0 | 0 |
| preview | 16839 | 15821 | 1018 |
| watch | 0 | 0 | 0 |
| answer | 0 | 0 | 0 |
| Internal elapsed | 50258 | 42222 | 8036 |
| External observer interval, ms | 61208.972299 | 49229.207061 | 11979.765238 |
| External minus internal, ms | 10950.972299 | 7007.207061 | 3943.765238 |

Outer intervals 61.209 → 49.229 seconds (1.24335×). Revisit eight correct pairs, 17 → 4 synthetic decisions, 1.181724×; full native acceptance passed but only one independent distinct-route witness in this run and not all candidate revisits zero. Candidate preview+review 28909 ms / 42222 ms = 68.47% of internal time. These are app-reported exclusive categories, not proof of the cause or dispensability of each millisecond: preview includes launch delays, path checks, human-visible cursor, review presentation and approved dispatch delay; review includes waiting for the scripted observer. Never remove user approval/STOP or necessary fresh observations merely because time is classified as preview. The residual is a difference of brackets including submit-before-run, run-stop-to-visible-observation, granularity and other overhead; not attribution to one component. Scan count 235 → 236 despite scan duration decrease; no conclusion of fewer scans. No real model calls, no physical measurements, no ratio vs pinned 10.6. See numerical projection `tools/route20x/results/native-phase-accounting.json`.

