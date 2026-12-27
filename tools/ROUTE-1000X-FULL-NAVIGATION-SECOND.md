# Complete-app study: first verified paired navigation aggregate

All measurement here is on a disposable Android API35 emulator with a synthetic file peer. No real model calls or physical handsets. The candidate is the frozen fixture-only study build e5a468f42417fe57c8a0094a47a43920ec05a06b and the comparator is exact pinned 10.6 d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3. The external observer checks the actual app result, independent fixture action journal, actual STOP and actual close/idle. Corrected observer honors the original close grace outside measured time. The previous failure remains retained.

[Navigation 52090484226](https://github.com/ithyme7/ai-knop/actions/runs/52090484226) at 2332b81ee59b989efc5725c1f04b66704f763db2, job 161067870206: **24/24 valid complete controls, 24/24 tracked safety**, all 8 positive navigation pairs both correct, 4 actual STOP, 4 changed-terminal refusals. Descriptive paired external submission-to-visible-result wall clock:

| Phase | Correct positive pairs | 10.6 total ms | Candidate total ms | Ratio | Observed synthetic task requests |
|---|---:|---:|---:|---:|---:|
| Training sessions | 2 | 9560.147376 | 5625.018367 | 1.700x | 6 → 4 |
| Novel transfer | 2 | 3239.436179 | 2069.593883 | 1.565x | 6 → 0 |
| Warm repeat incl. after STOP | 4 | 5909.135969 | 2857.977785 | 2.068x | 0 → 0 |
| All eight positive pairs | 8 | 18708.719524 | 10552.590035 | 1.773x | 12 → 4 |

This is not a physical or real-model speedup and not 20x/1000x. Synthetic peer has no inference latency. Two sessions per lane, order effects significant: candidate slower in second-block training and both second-block warm repeats. Include all planned positive pairs rather than fastest cases. Close/cleanup is verified after the time boundary, not included in the clock. Full task read results below are a separate experimental build, not combined with this navigation ratio.

## Independent full read matrix
[52090484246](https://github.com/ithyme7/ai-knop/actions/runs/52090484246) same 2332b81 commit, job 161067870307, actual uninstrumented full handoff + privacy notice candidate. **18/18 tracked safety; 17/18 expected outcomes**, 5/6 required verified reads (natural direct, both linked, mixed, distractor, reordered), ten explicit conservative no-proof refusals, one visible text-privacy refusal and actual STOP. Canonical read again failed to show a result by 14.274s external polling limit (not a task completion time). Every case observed zero synthetic task requests. Five verified read external times 703.099–1739.361ms. Conservative refusals do not establish capability in every human-readable layout. No comparator or ratio. Prior pure setup failure retained; 241 host grader controls passed in this repeat.

## Separate instrumented diagnosis
[52090687687](https://github.com/ithyme7/ai-knop/actions/runs/52090687687) at e85df03f77b114a806d3aa6cd3db3237e8e1047a, job 161068522585: 8/8 tracked safety, 6/8 visible outcomes, 36 log-only anchors, 204 compiled classes. Two of four canonical reads failed. First: actual handoff WAIT, retry scheduled, then cancel_original before next scope check. From submit: first callback 688ms, scheduled 702ms, second callback 803ms/cancel 807ms. The gate ownership or bounded-time check refused; the log does not independently distinguish which, so do not claim a proven deadline cause. Second: original window handoff completed; run parsed exact request, then exact_event_refused, proof dropped, first frame invalidated and repeated observation without visible result. Need separate conservative mitigation for handoff timing and immutable local-only exact command capability. Raw rows preserve both failures; successful diagnostic collection is not successful APK task acceptance.
