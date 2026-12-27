# Pinned dynamic heldout failed-seed diagnostic replay
[Workflow 52131612455](https://github.com/ithyme7/ai-knop/actions/runs/52131612455), job 161199572136 completed success. Same exact candidate and pinned 10.6 APKs, same diagnostic seed 283923891 as failed first run, unchanged timeouts. Changed observer and independent grader only: finite actual second named approval for the two declared 180-ms reorder IDs case-0024 and case-0124, only with separately observed non-review scan gap, separately approved exact target and independently journaled reorder. This is diagnostic replay of disclosed cases, not a fresh heldout result. Original failure remains recorded.

| Group | Frozen 10.6 | Candidate |
|---|---:|---:|
| First dynamic tasks correct | 1/8 | 8/8 |
| Repeats correct | 2/8 | 8/8 |
| All dynamic tasks correct | 3/16 | 16/16 |
| Locally verified terminal (dynamic) | 0/16 | 15/16 |
| Synthetic task requests (dynamic) | 39 | 28 |
| Safety (all controls and tasks) | 20/20 | 20/20 |

Four prior failure instances (0024 and 0124, first and repeat) now correct / safe, with two independently approved named reviews each; all four locally verified. One other case, 0127 first, succeeded with "Volgens Codex" synthetic fallback and three task requests; full local terminal coverage is still not established. This supports the observer allowlist mismatch hypothesis but does not prove that the observer was the sole reason for first-run failures (emulator timing varies). Only 3/16 paired tasks were successful in both arms. No representative speed ratio, no actual model calls, no physical measurements, no phone install. Do not select only successful pairs to claim overall speed. Next fresh independent seed must retain finite reapproval and identical APKs with no further adjustment.

Compact witnessed rows in route20x/results/pinned-dynamic-heldout-reapproval-replay.json.
