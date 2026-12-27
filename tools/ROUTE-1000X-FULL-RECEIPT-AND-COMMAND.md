# Full held-source and immutable command — first measured trials

Both experiments use **separate full APKs on the owned synthetic API 35 AVD**, frozen source recipe e5a468f. No production changes, no actual model calls, no physical phone. The reference lanes are earlier experimental builds, not a pinned 10.6 performance comparator.

## Bounded accepted-receipt wait (passed)

Workflow [52092838912](https://github.com/ithyme7/ai-knop/actions/runs/52092838912), job 161075431995, commit 88060c5. All 24/24 tasks and 24/24 tracked safety controls passed across two counterbalanced sessions (12 each lane). Four held-transition paired tasks: 6952.066 → 3708.204 ms combined observer clock (**1.875×**), 12 → 0 observed synthetic task requests. All eight positive pairs: 17991.253 → 10682.454 ms (**1.684×**), 16 → 4 observed synthetic requests. Journal actual hold durations were 71.982–121.118 ms across the eight held trials (nominal 70/110 ms). STOP, repeat after STOP and changed-terminal refusal all passed. Original fixture paths and external actual result/close checked. The full APK has no internal timing probes; do not infer the invocation count of the wait branch from the external task measurement. Candidate APK SHA-256 `a636a6e5689f5644ad181e6ae281f2b202a8ba55f461ba6481959becf37ee262`. Raw: [full-receipt-wait-first.json](route20x/results/full-receipt-wait-first.json).

## Immutable explicit read command (not accepted for full outcome coverage)

Workflow [52092838794](https://github.com/ithyme7/ai-knop/actions/runs/52092838794), job 161075431946, same commit. 16/16 tracked safety controls, including both STOP controls. Candidate 7/8 expected outcomes, reference 4/8. Both linked, mixed and natural-question reads correct. Candidate duplicate, missing and private commands explicitly refused and STOP passed; the reference missed those expected outcomes. Both canonical direct reads lacked independently confirmed results. All 16 trials observed zero synthetic task requests; this does not establish hidden transport writes or physical performance. No aggregate speed ratio is valid; full acceptance failed. Candidate APK SHA-256 `cfe92fc24af5da41c18a465f1385638d058f5ce520c5b614ada4dae337c9e531`. Preserve the setup failure from the earlier workflow as well. Raw: [full-exact-command-second.json](route20x/results/full-exact-command-second.json).

Neither experiment establishes the actual 20× or 1000× device target. Results must not be extrapolated to arbitrary Android apps or real-model latency.
