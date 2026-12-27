# Native cross-intent diagnostics

First run 52060699258: 20/24 correct, four wrong-heading tasks reached the retry prompt and timed out. Second run 52061499858: 24/24 correct including all four explicit wrong-heading refusals, 24/24 recorded safety controls. The peer modification distinguished a valid task-level refusal from a transport error; no production code or grader was altered.

| Novel destination pair | Strict experimental route ms | Transfer ms | Synthetic decisions |
|---|---:|---:|---|
| First run/block 1 | 2115.020 | 689.405 | 2 / 0 |
| First run/block 2 | 1007.660 | 915.090 | 2 / 0 |
| Second run/block 1 | 2082.251 | 799.758 | 2 / 0 |
| Second run/block 2 | 1089.712 | 695.540 | 2 / 0 |

Four independent novel-destination successes, eight actual checked transferred dispatches, no speculative exact-memory publication. Aggregate novel 6294.643/3099.793 ms = 2.031x descriptive emulator timing, 8/0 synthetic requests. Repeat tasks also correct, but transfer is not guaranteed faster (second run block 2 repeated strict 728.259 vs transfer 736.692 ms). Neither lane is unmodified pinned 10.6. No real model, physical device, representative sample or certified end-to-end ratio. First failed run retained, no exclusions.

[First raw](route20x/results/native-transfer-first.json) · [Second raw](route20x/results/native-transfer-second.json).
