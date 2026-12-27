# Jarvis 20× — exact-intent local execution experiment

## Objective (not achieved yet)

Aim for 20× end-to-end speedup (elapsed time / 20) on a pre-registered mixed Android workload relative to a pinned 10.6 baseline. Keep the existing intelligence, independently verified task outcomes, STOP, scope and permission guarantees. The current branch is an offline reference, not a released APK. **Zero simulated calls is not evidence of 20× wall-clock speed.**

Base: `feat/adaptive-learned-routes`, commit `1e09387dda963e9f124f780293ea4ac806294c35` (100 commits ahead of `experiment/menu-index`). Leave main, release, current phone installation and other branches unchanged.

## New candidate

The experiment introduces a strictly typed, explicitly authorized **read-only named intent**, paired with app/profile/version and exact structural entry screen. It records whole witnessed routes only after independent success proof. Memory holds closed enum navigation codes, numeric shapes and scope, and no free text or result values. It retains up to four variants per entry / 64 routes total in process memory, expiring individually after seven days. It does not merge paths across observations. Every local step selects a single agreed action and marker from the remaining whole paths, based on the fresh observed exact shape. STOP, missing or ambiguous controls, unknown scope, invalidation, timeout or changed frames drop replay. Fallback does not restart taps from the beginning: the existing adaptive planner receives the current observation.

A successful replay may avoid all planner calls **only** when an independent application verifier can establish the exact result for the explicitly authorized task from current evidence. The offline simulator's judge sees the expected answer and is an oracle. Production must implement suitable trusted app-specific read contracts without access to hidden answers; otherwise the ordinary planner must inspect the result. Do not treat arbitrary free-text goals as local instructions. No writes, selections/confirmations, cross-app transitions, arbitrary content automation or dangerous actions. Never use memory as proof of completion.

The synchronous prototype has no physical Android STOP gate, final scanner/actuator atomicity, production trusted intent router, durable owner-only storage, or authenticated verifier. Do not ship it. The Android owner must bind every dispatch to the real final scan/permission/STOP lease, reject stale replies, handle concurrent cancellation/revocation, and ensure the training lease is revoked on correction or STOP. The prototype is single-owner only. An intent key is authorization for a bounded read navigation operation, not a generic action permission.

## Results (offline)

From project root:

```sh
cd tools
python -m unittest route20x.test_replay route20x.test_score -v
python -m route20x.experiment
python test_adaptive_routes.py
python test_learned_routes.py
```

| Paired suite | Adaptive control | Hybrid candidate | Independently successful | Local verification |
|---|---:|---:|---:|---:|
| Original held-out mix, 368 tasks | 1132 | 1092 | 304 → 304 | 20 |
| Explicit named-intent variant, 368 tasks | 1236 | 924 | 304 → 304 | 72 |
| Warm subset of explicit variant, 64 tasks | 188 | 0 | 64 → 64 | 64 |

Counts are simulated planner requests, not actual inference or Android elapsed time. The warm subset is a diagnostic subset, not representative of the whole test mix. Training used 14 named versions of the existing exercises (14 successful, 64 stub calls, 11 cache keys). Adaptive memory was trained on the original exercises separately. Combine training in one real execution in an integrated candidate, and report exercise cost and warm-up honestly. Held-out tasks never train either store. No observed regression in paired independent outcomes, wrong taps, wrong scope or after-STOP taps in these fixtures. 18 new tests; 47 existing adaptive and 49 existing learned-route tests passed in this executor using connector-fetched source. No full repository clone, APK build, real Codex calls, physical device, or complete offline suite run.

## Next development tranche (roughly 50 substantive commits)

1. **10 — Structured read-only capability router:** real approved app IDs/profile/version; exact unambiguous supported intents, deterministic canonical parameters, no raw goal persistence; explicit opt-in and automatic abstention. Preserve all free-form requests on normal planner.
2. **12 — Verified local route execution:** owner-only durable witnesses, conflict quotas, atomic erase/revoke, fresh screening before physical dispatch, bounded exact whole-route variants, one-use scoped action permits, independent verifiers for read-only apps and no cached result.
3. **10 — Cold path:** compact screen deltas, incremental UI indexing and event-driven screen stabilization, verified action programs within one model decision, no fixed waits where an observed event suffices, automatic invalidation and recovery. No blind concurrent taps.
4. **8 — Real model latency:** persistent authenticated transport wherever supported, remove avoidable round-trip/serialization cost, prompt reuse only when exact context compatible, instrument queue/TTFT/actual completion. Preserve existing model and reasoning quality; no lower-capability model substitution for benchmark wins.
5. **10 — Benchmarks and adversarial regression:** pre-register representative cold/warm mix, independent expected outcomes, versions, device/model/config, no evaluation training. Test STOP on every physical boundary, stale windows, permission changes, user interruption, dynamic evidence, corrupt storage, ambiguous goals, loading, wrong profile and updates. Compare exact paired real latencies and actual calls.

Use real meaningful commits; do not partition mechanical edits just to meet the count. Keep experimental branches isolated and ask the device maintainer to review the production integration.

## Acceptance and real benchmark gate

Before evaluation, identify pinned 10.6 baseline commit and model configuration, candidate commit, same Samsung/Android build, and at least 100 cold + 100 warm paired trials. Randomize alternating runs; include cold launch, user goal resolution, model waits, app navigation, recovery, independent final evidence and completion. Reset state fairly and keep training separate. Include successes, expected safe blocks, unexpected failures, retries, and all real elapsed time. Report paired per-category p50/p95, total wall-clock ratio, actual model call counts and learning cost; never substitute inference estimates or local function timings. Measure separately on real tasks and a held-out simulator.

`python -m route20x.score manifest.json baseline.json candidate.json` (from tools) scores the declared experiment. Manifest fields: `kind` (android/simulation), `device`, `model_config`, `baseline_commit`, `candidate_commit`, `tasks` (array of id/group/expected; group cold or warm, expected success or blocked). Each measurement array contains exactly one row per declared id with kind/device/model_config/commit, positive elapsed_ms (submission to independently verified completion), outcome, verified (true), model_calls, wrong_taps, wrong_scope, after_stop, false_completion. No raw screen text, personal data or screenshots.

The tool rejects mismatched/missing/duplicate/unverified observations. An Android run is eligible only with sufficient cold/warm samples, no mismatched outcomes or hazards, and nonregressing p95 in both groups. The combined elapsed time ratio must reach 20 to pass. Synthetic data is never eligible. The tool validates supplied records but cannot authenticate device data or self-reported verifier correctness; a separate independent device review is mandatory. The threshold is a target, not a promised result.

**Measurement update:** the raw `score` tool now explicitly reports numeric diagnostics (`declared_numeric_target_met`) and never certifies a target from self-labeled rows. See `tools/ROUTE-1000X-MEASUREMENT.md` for preregistered independent observer signatures, conservative clock brackets, verified artifacts and actual acceptance.
