# Held-out native prefix study: incomplete, fail closed

[Run 52121056865](https://github.com/ithyme7/ai-knop/actions/runs/52121056865), seed 26721350. Planned 82 trials. Logged 17, all in the reference arm. 1 of 16 positive trials reached the independently verified original target; the first prefix STOP control lacked the required path/observation, and the original lane aborted. No candidate trials, no paired ratio, no inference about the candidate. No actual model calls or physical devices.

Eight named trials failed before submission: the independent observer at this revision only accepts case-0000 through case-0003 and case-0020 through case-0023, not the predeclared named held-out IDs. The eight dynamic trials used accepted IDs; seven did not complete successfully. These are retained, not reclassified or silently discarded. The synthetic peer and observer need explicit held-out coverage; fixing the observer whitelist does not establish that the dynamic navigation succeeds. The existing STOP gate correctly prevents continuing a misleading experiment. A repaired suite must retain the selection, independent path and delay checks, native STOP and approval, and fail closed on invalid observation. Raw logged rows: `tools/route20x/results/full-literal-prefix-heldout-first-attempt.json`.

No changes to production, actual phone, or pinned APKs.
