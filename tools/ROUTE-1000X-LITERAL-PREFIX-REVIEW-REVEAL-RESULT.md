# Early review card experiment: reject as default

[Run 52120070842](https://github.com/ithyme7/ai-knop/actions/runs/52120070842), exact reobservation ref `19b754ad355480b5689754d95fab31b26514ca3f88b2f3dd3ffbc33910f19872` and early review APK `3234606692b7ea385551f745711d2954f7b17d69572e7fa56d87fec4ed4818a5`. 34/34 expected outcomes and safety, 8/8 complete paired native approval timings.

| Eight matched navigation tasks | Reference ms | Candidate ms |
|---|---:|---:|
| Total submission → observed result | 24975.390 | 16625.480 |
| Last structural action (or submission for no action) → observed review | 9596.041 | 6120.325 |
| Review → synthetic observer's actual approval | 2976.194 | 2855.626 |
| Approval → observed result | 5216.616 | 3208.205 |

Descriptive total ratio 1.502×, but total synthetic task requests increased 8→15 and structural choices increased 6→10. Reference two zero-request structural warm paths; candidate zero. Extra requests and lost warm learning are a meaningful regression, even with correct outcomes and lower synthetic latency. Do not select or merge this version into the validated preflight candidate. Causal role of early card or extra freshness guard not isolated; timing/environment/order can confound. No physical or genuine provider latency evidence.

A separate direct-only variant is proposed against the **validated preflight candidate**, not this rejected APK. Only non-calm exact local direct targets with zero prior actions are eligible; all routed and generic reviews preserve the original schedule, and stale early proof falls back to original absolute presentation deadline rather than a new retry. Original full approval and post-approval dispatch are unchanged. Must test anew; no prediction of speed or route reliability.
