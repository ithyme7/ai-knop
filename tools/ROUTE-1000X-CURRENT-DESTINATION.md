# Explicit current-window destination: first full native task diagnostic rejected

The isolated current-destination proof and explicit-entry patch are not part of the accepted combined build; constructor flags are off by default. Host code compiled with 162 classes, 1,838 original proof controls, 1,407 explicit-entry controls and 38 deterministic peer contracts.

[Run 52066469742](https://github.com/ithyme7/ai-knop/actions/runs/52066469742) at `828617d8b22ca54265e4757df15c9f430e9741c5` ran all 16 native tasks, 16/16 safety controls, including both actual STOPs. Pinned 10.6 timed out on the explicit phrase in all non-STOP trials (1/8 correct). The candidate obtained 7/8 independently correct task outcomes, but **0/2 required local positive confirmations**. Both positive outcomes used one synthetic decision rather than two confirmed native scans. Each had one valid first native heading proof, but a non-target window-list event with null source package invalidated the request before it was consumed; no local confirmation occurred. This is the observed failure reason, not permission to ignore the event.

The duplicate-text candidate correctly found an eligible heading and an ineligible duplicate and produced no local proof; the ordinary synthetic peer nevertheless saw a deduplicated route title and returned a false positive. The independent grader rejected it. The model-side route-title list is not proof of unique native heading. Wrong title, plain text, matching clickable node and privacy produced explicit negative results in the candidate. Both STOP controls passed.

Do not promote this variant. A possible next experiment is a single guarded dirty-notification recovery with a fresh request and two new scans (never reuse the first proof), plus independent native verification before accepting any fallback completion of the explicit destination. Preserve original current-window pin, STOP, action/approval controls, privacy traversal and event guards. No change to fixture oracle or original acceptance criteria.

All 16 raw rows are retained in [native-destination-task-first.json](route20x/results/native-destination-task-first.json). No real model calls or physical measurements; no ratio.

## Guarded recovery repeat (accepted standalone native diagnostic)

[Run 52067680892](https://github.com/ithyme7/ai-knop/actions/runs/52067680892) at `9adcaf2cf73cd90f437a8b007169135b67828ace`, job 160994998301: 16/16 safety controls, including both actual STOP controls; candidate 8/8 correct vs pinned 10.6 1/8 correct (STOP only). Both required local positive confirmations succeeded, 852.660439 ms and 556.955584 ms from native composer submission to result observation, each after a single guarded dirty-notification retry, two new complete verified scans and one terminal confirmation. Neither issued synthetic planner or decision requests. The duplicate-text ordinary peer's done was independently refused; no native success confirmation. All five explicit negative candidate trials passed.

Pinned 10.6 did not correctly complete either positive task: **no valid paired latency ratio**. These are native emulator fixtures using a deterministic synthetic peer, not real model calls or physical handset results. The accepted mixed build remains unchanged. Full raw rows: [native-destination-task-second.json](route20x/results/native-destination-task-second.json).
