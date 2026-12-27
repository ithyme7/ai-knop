# Combined read + navigation: first preservation trials
Exact combined unsigned APK fec8f119b4a9ad8e2ba67577bd7ec5ad641c6525d36f64e352542c92ea448f5a.
All runs on separately owned API35 hosted AVD, scripted independently observing Android UI, synthetic peer, no real model calls or physical devices. No comparison to pinned 10.6 here.

[Separate gates 52131037972](https://github.com/ithyme7/ai-knop/actions/runs/52131037972):

| Gate | Accepted experimental reference | Integrated | Paired independent correctness and safety |
|---|---:|---:|---|
| Named | 14 synthetic task requests, 2 zero-request full structural paths | 9 requests, 3 paths | 17/17 each, all safe |
| Dynamic | 19 synthetic task requests, 8 local terminals | 15 requests, 8 local terminals | 13/13 each, all safe |
| Exact read | 0 requests | 0 requests | 11/11 each, all safe |

Read reference and integrated have seven positive timed reads each: 10179.717963 ms vs 10037.904993 ms (1.014x). Not pinned baseline speed. Do not compare ratios across different populations or infer real model latency.

[Same-process mixed schedule 52131450434](https://github.com/ithyme7/ai-knop/actions/runs/52131450434), job 161199046396: **FAILED** full acceptance, despite 14/14 independent correctness, 14/14 safety and 14/14 same PID. All seven read-lane tasks had zero synthetic requests; all three warm navigation repeats still requested the synthetic peer (1, 2, 1 respectively). No zero-request structural repeat witness after an intervening read, so integrated warm-route preservation is not established. This does not yet identify a memory reset: first training also may have failed to publish, or combined fixture conditions differ. Need an adjacent repeat control in the same combined fixture, and an interleaved repeat after independently demonstrating a learned prefix, counterbalanced and without weakening guards. No promotion or phone installation.

Compact source-observed rows are in route20x/results/full-combined-read-nav-preservation.json; original workflow logs give approvals, fixture journal and wire evidence. 
