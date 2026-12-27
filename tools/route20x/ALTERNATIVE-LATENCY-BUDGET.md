# Accepted alternative-start warm revisit phase budget
Exact 8 complete paired native revisit tasks in successful workflow 52134490584. Strict source and clock binding in alternative_latency_budget.py; unit tests verify wrong APK, missing/duplicate trial, unsafe/incorrect path/clock, model or candidate request are rejected. Only independent synthetic observer clocks, no actual provider/handset.

| Eight paired warm revisits | Reference (ms) | Candidate (ms) |
|---|---:|---:|
| Submission → separately observed target review | 11328.155374 | 9302.253632 |
| Observed review → actual approval dispatch | 2935.394937 | 2844.560151 |
| Dispatch → independently observed result | 3571.266306 | 3566.032454 |
| Total | 17834.816617 | 15712.846237 |

The candidate removes all 16 synthetic task requests. Most saved time in pre-review (2025.902 ms); post-approval is essentially unchanged. Average candidate 1162.782 ms pre-review, 355.570 ms review→approval, 445.754 ms post-approval. If that *scripted* review interval is held unchanged, even eliminating all other time would cap this comparison at 6.269798x. The target durations of 20x/1000x on this **experimental reference**, not pinned 10.6, would be 891.740831 / 17.834817 ms across all eight tasks. Conditional arithmetic, not a physical/human floor and not justification to remove user review. Prioritize pre-review startup and structural observation overhead while keeping original fresh dispatch, actual approval and proof. Real model and physical baseline timings still missing. No physical speed claim. See compact source-bound clocks and generated phase budget JSON.
