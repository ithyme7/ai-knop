# Direct-only named review reveal — native paired result

[Run 52122411553](https://github.com/ithyme7/ai-knop/actions/runs/52122411553), successful, 34/34 independent expected outcomes and safety controls, including actual named target approval and STOP. Exact reference preflight APK `3d41a6a2720fc7273d19bb4f9fbde6c6a6533003614d6cea75c26d74855b32e1`; candidate `853a21b9daba2068bb81a592e72eb39999562951455c998688e73e9f04f3441a` source `8bf1fdb72e1525ebc4b7df98d44875039ba63f129da2c28e56917c80a8f92f09`, 184 compiled classes each. Same uninstrumented full source recipe, independent seed 407080885, synthetic file peer. The restricted patch changes only presentation time of a direct target before any action, not approval/dispatch.

| Paired group | Reference total ms | Candidate total ms | Ratio |
|---|---:|---:|---:|
| All 8 navigations | 23007.703 | 16631.692 | 1.38337 |
| 2 direct | 9495.501 | 3411.381 | 2.78348 |
| 6 structural | 13512.202 | 13220.311 | 1.02208 |
| 4 repeats | 9231.846 | 7320.801 | 1.26104 |
| 2 direct anchor-to-card intervals | 6094.778 | 1693.410 | 3.59912 |
| 6 structural anchor-to-card intervals | 3835.260 | 3789.981 | 1.01195 |

All preregistered gates passed. Warm requests 1→0, warm structural choices 0→0, complete warm structural replays 3→3. All navigation synthetic requests 6→5, structural choices 5→5, named choices 0→0. Direct actual observed review-to-approval interval 782.751→718.166 ms; all navigation 2937.921→2873.643 ms. The nominal changed presentation delay is 350→60 ms only for a current exact local direct target. The much larger observed interval change **cannot be wholly attributed to the 290 ms timer**: direct first-task reference 6477.608 ms vs candidate 2183.530 ms includes process/scheduling variation. Omitting that one pair gives 1.14410× over the remaining seven; omitting both direct pairs gives 1.02208×. No physical or human approval latency claim.

This passes the experimental advancement gate, not a physical 20×/1000× result or production approval. Compare directly to pinned 10.6 before claiming any cumulative ratio; do not multiply previous experiments. Raw rows: `tools/route20x/results/full-literal-prefix-direct-review-reveal-first.json`. Zero actual model calls, zero physical devices. Main and handset remain untouched.
