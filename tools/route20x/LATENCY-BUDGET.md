# Measured latency budget: approval and application waits

The target remains 1000x end-to-end versus pinned 10.6, with at least equal user control. This budget does **not** substitute a CPU comparison or use these experimental references as pinned 10.6. It quantifies why skipping model calls alone cannot establish that claim.

Reproduce with `python3 tools/route20x/latency_budget.py` from the repository. It uses only accepted full study logs already committed. It checks correct paired positives, original monotonic clock bounds, actual observed review intervals, and uses the union of review and separately observed app wait intervals so overlapping time is never added twice.

| Eight correct same-task pairs | Named review + recovery | Dynamic loading + recovery |
|---|---:|---:|
| Prior experimental reference, total submission-to-observation | 28,453.401 ms | 38,316.418 ms |
| Candidate total | 17,791.386 ms | 26,438.081 ms |
| Candidate actual approval count | 8 | 15 |
| Candidate observed review-to-approval time | 2,915.989 ms | 5,371.750 ms |
| Candidate observed fixture wait intervals | not counted | 2,683.345 ms |
| Reference total divided by 20 | 1,422.670 ms | 1,915.821 ms |
| Reference total divided by 1000 | 28.453 ms | 38.316 ms |

The actual candidate observer-to-approval interval alone exceeded even the 20x total target for these experimental comparisons. If the measured approval and application intervals were held unchanged and every other candidate cost could vanish, the conditional ceiling would be approximately 9.76x and 4.76x respectively. This is a hypothetical lower **elapsed-time budget under this observed AVD protocol**, not a universal bound: external observer timing has variation, real human timing was not measured, application waits differ by app, and the reference is experimental. No physical minimum or production 10.6 speedup is inferred. Do not remove approvals or declared waits to meet a ratio. Optimize the removable work, then separately measure representative cold/warm tasks on the same handset and actual model link as required by the signed study protocol.

Sources: [named paired run](https://github.com/ithyme7/ai-knop/actions/runs/52109469857), [dynamic paired run](https://github.com/ithyme7/ai-knop/actions/runs/52107947558), [physical measurement protocol](../ROUTE-1000X-MEASUREMENT.md).
