# Whole-route suffixes, scoped model authorization, and real-device speed budget

This is a candidate for PR #11, following its entry-only exact-intent prototype. The parent route-learning branch is still unchanged. No production APK, model connection, or phone installation was modified.

## Why this follows the 20× target

The previous experiment reached zero simulated planner calls on 64 warm exact tasks, but only 3.5% fewer calls on the original mixed suite. It did not recover when a known route started from a later screen. This tranche:

- Builds an indexed suffix for each structurally witnessed point in a complete route (no graph stitching or unproven route construction). Expiry is per original witness; conflicting whole routes must agree on their next action+anchor or abstain.
- Makes re-entry depend on a trusted read-only task, same scope/window/generation, accepted causal receipts and no revisiting a prior action or menu. Task age and cancellation apply to every local burst, including re-entry.
- Optionally exposes at most four destination/first-action/maximum-length offers to one existing model decision. An explicit matching ticket selection authorizes a bounded read-only target. Invalid, stale or mismatched tickets cannot arm a route. Generic/free-form tasks need a separate trusted read-only classification first; the experiment does not implement that classifier. The simulator policy stub matches its public goal and normal first action. It is not proof that a real model will select offers correctly.
- Preserves normal adaptive planner fallback and independent final evidence. A second benchmark arm intentionally uses the model for every final answer because the offline world judge is an oracle which production cannot assume.

## Reproduce offline

```sh
cd tools
python -m unittest route20x.test_continuation route20x.test_replay route20x.test_score route20x.test_phase_budget
python -m route20x.continuation_experiment
python -m route20x.lookup_bench
```

All 33 route20x tests passed in the Linux executor; the earlier 47 adaptive and 49 original learned-route regression tests had already passed. No APK or full repository build.

| 368-task suite | Adaptive baseline | First entry-only | Suffix only | Model authorizes, local oracle | Model authorizes, final answer still model-verified |
|---|---:|---:|---:|---:|---:|
| Original intent mix | 1132 | 1092 | 1092 | 912 | 1040 |
| Explicit named variant | 1236 | 924 | 780 | 780 | 908 |

Every column achieved the same 304 intended successes and 64 intended blocks, without wrong taps, wrong scope, or after-STOP taps in these fixtures. These are simulated planner requests, not actual inference latency. 128 tasks locally verified in the mixed compiled arm; the no-oracle fallback arm verified zero locally and is a more conservative assumption pending real app-specific verifiers. Warm training remains separate; no held-out writes.

### Actual local CPU timings

The index precompiles immutable whole-route suffixes rather than scanning every entry on each lookup. Matched exact-entry lookup results, 7 alternating-order warm trials, 100 repeats per witness per trial, median trial ns/lookup, same executor:

| Witnesses | Old lookup | Indexed lookup | Ratio |
|---|---:|---:|---:|
| 1 | 5,200 ns | 1,450 ns | 3.58× |
| 16 | 13,545 ns | 1,708 ns | 7.93× |
| 64 | 48,144 ns | 1,905 ns | 25.27× |

A second run observed 28.29× at 64 witnesses (48,171 ns → 1,703 ns). The benchmark is actual elapsed local Python CPU-path time, not Android or model time, and varies with the executor. Index rebuild cost occurs only when witnesses change. Capacity is 64; do not infer a 25× improvement at other memory sizes or across an entire task.

## Measure the real bottleneck before pursuing 20×

The source for the fixed 10.6 reference is `experiment/menu-index` commit `d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3` (manifest versionCode 66). This exact source revision still needs to be matched against the handset APK and Termux configuration. The branch `speed/jarvis-direct` was observed at 10.3, so do not mistakenly use that as the 10.6 reference.

The existing 10.6 numeric trace has `phases` and `perf` with total elapsed time. The new `phase_budget` tool consumes explicitly selected owner-only real trace files using the existing trace validation and privacy-safe reader. Separate cold and warm runs in advance, keep the same device/model configuration, and do not reuse trace files. It emits only aggregate phase time and model/local decision counts, no task text, app IDs, timestamps or raw rows.

```sh
cd tools
python -m route20x.phase_budget --cold /path/to/cold1.json /path/to/cold2.json --warm /path/to/warm1.json /path/to/warm2.json
```

Capture traces locally with the existing task logger on the device; copy only the aggregate output if desired. This cannot authenticate or grade final task outcomes; use the independently scored paired acceptance manifest from OPDRACHT-20X.md for that. The trace's model decision count is not guaranteed to equal every underlying provider API call, and trace elapsed time may omit submission-side work. Treat the calculated ceiling as optimistic on the recorded interval.

For 20× total speed, the entire new run must occupy at most 5% of the baseline wall time. If the measured non-decision phases already exceed that 5% budget, eliminating every model decision still cannot reach 20× on its own. In that case prioritize slow app launch/loading, accessibility tree scanning, and physical event settling; do not weaken privacy/STOP/freshness checks. A genuine 20× end-to-end result remains unproven until real paired handset traces and an independent correctness review are available.
