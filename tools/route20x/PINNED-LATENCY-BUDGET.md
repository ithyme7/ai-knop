# Pinned 10.6: observed UI phase budget

Source: [exact pinned 10.6 paired AVD run 52123722897](https://github.com/ithyme7/ai-knop/actions/runs/52123722897). See also [full study result](../ROUTE-1000X-PINNED-DIRECT-REVIEW-FIND-FIRST.md). All eight navigation pairs independently correct/safe, exact alternative wording in both arms. No provider or handset measurement. Reproduce with `python3 tools/route20x/pinned_latency_budget.py` and `python3 tools/route20x/test_pinned_latency_budget.py`. Nine negative mutations fail closed. Use total integer nanoseconds before division; review intervals are disjoint, observed monotonic clock intervals within each trial.

| Eight paired navigations | Exact 10.6 | Candidate | Difference |
|---|---:|---:|---:|
| Submission → visible review | 19,625.195 ms | 9,042.470 ms | -10,582.725 ms |
| Visible review → approval dispatch | 3,149.042 ms | 2,853.999 ms | -295.043 ms |
| Approval dispatch → observed result | 5,945.043 ms | 3,249.503 ms | -2,695.540 ms |
| Total | 28,719.280 ms | 15,145.972 ms | 1.896× |

82.35% of synthetic task requests disappeared (34→6); 47.26% of this observed total time disappeared. The largest absolute observed saving is before review. Candidate remaining pre-review time is 9.042 s; post-approval time is 3.250 s. The remaining review interval is 2.854 s across eight actual native approvals. It exceeds the total 20× budget (1.436 s) and the total 1000× budget (28.719 ms). **Conditional** ceiling with precisely these observed candidate review intervals unchanged and all other costs removed: 10.063× relative to this particular pinned baseline. Cold/first ceiling 11.468×; warm/repeat 8.672×. Not an absolute floor, human response measurement, model performance estimate, or guaranteed limit on a different task set. This observer is synthetic and its pacing is not representative of a person. Keep mandatory approvals and independent correctness; do not remove time from the denominator or bypass confirmation. Physical tests must preserve the same task start/end and approval protocol in both arms. Measure real provider latency and no-approval tasks separately where the same defined permission policy actually allows them.
