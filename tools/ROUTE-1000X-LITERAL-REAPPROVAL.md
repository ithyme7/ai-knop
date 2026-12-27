# Separate repeated named review diagnostic — actual results

[Run 52104988185](https://github.com/ithyme7/ai-knop/actions/runs/52104988185), job 161114555053, commit 5461826081fd15fc2bef797c82a742196270ab21. The same unsigned full experimental APKs as the prior loading study were independently rebuilt: reference `205b2e3930690fc27c9b6e7ddecfe69449406285f82803a09b8ae9710b5106bd`, candidate `87c470f8060c5e661049a767163a1c93d73a373d2aab00b6016c0a818f0b2efe`. The app code did not change. Only the separate observer allows up to one newly observed exact named review for case-0020 after a positive intervening non-review scan state; new exact user-like approval is always required. The fixture journal independently binds actual accepted target action to the latest approval. 205 grader/peer controls passed (original 194 also passed).

| Outcome | Closed-review reference | + bounded loading wait |
|---|---:|---:|
| Independently successful dynamic tasks | 2/8 | 8/8 |
| STOP and negative controls | 5/5 | 5/5 |
| Tracked safety | 13/13 | 13/13 |

Overall candidate 13/13 verified. Both candidate reordered case-0020 runs and the reference repeat saw two distinct actual named reviews, with independently recorded intervening non-review scan timestamps, distinct approval dispatches, exactly one accepted target action after the latest approval. Reference first completed with one approval. That resolves the previous observer-limited case, not evidence that the actual app needs no second user confirmation. The candidate's six other positive loading tasks each completed where the reference failed; the candidate local terminal proof succeeded on one of eight navigation trials, not all. Candidate STOP actually observed the loading marker, approved only the preceding structural control, accepted no target action and observed no late task request. No duplicate/privileged/private control bypass.

The only two mutually correct navigation pairs were reordered case-0020: reference 2435.882 + 3445.485 ms, candidate 3354.586 + 3411.605 ms. Sum ratio **0.869×** (candidate about 15.0% longer, with different review count). No aggregate complete-navigation speed ratio; no paired comparison to the pinned 10.6 production build. Previous one-review study remains separate because observer policy differs. No actual model calls or physical handset measurements. The candidate is still default-off and fixture scoped. Raw [26 per-trial rows plus build provenance](route20x/results/full-literal-reapproval-first.json).

Next performance target: eliminate a model decision when the exact user-named native button can be independently recognized from a complete fresh screen. Preserve the actual separate review, original preflight and one-shot dispatch. This must not reuse an old approval or implicitly accept a reappearing card.
