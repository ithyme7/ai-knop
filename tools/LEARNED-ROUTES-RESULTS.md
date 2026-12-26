# Offline learned-route benchmark results

Run on the Linux development executor, Python 3.12.16; fixed seed `27122026`, 12 repetitions across 17 scenario types. Independent held-out data contains 204 cases. Each evaluated arm starts each task fresh; no test task changes the DB. Train only on six separate solved exercises across three fictional app scopes. The planner is a fixed deterministic policy, not Codex. The world alone holds expected transitions and actual answer. No external API or phone was used.

## Paired results

| Metric | Disabled | Empty | Trained |
|---|---:|---:|---:|
| Independent task successes | 156 | 156 | 156 |
| Simulated planner requests | 684 | 684 | 588 |
| Guarded local taps | 0 | 0 | 96 |
| Offered paths (tasks) | 0 | 0 | 168 |
| Fallback events | 0 | 0 | 96 |
| Incorrect taps | 0 | 0 | 0 |
| Wrong-app taps | 0 | 0 | 0 |
| After-STOP taps | 0 | 0 | 0 |
| Incorrect completion claims | 0 | 0 | 0 |
| Max route-summary bytes | 0 | 0 | 100 |
| Max added payload + schema bytes | 0 | 0 | 412 |
| Total added payload + schema bytes | 0 | 0 | 66752 |
| Local p50 (µs) | 0.93 | 50.64 | 69.28 |
| Local p95 (µs) | 2.05 | 481.33 | 366.35 |

**14.04% fewer simulated planner requests** (684 → 588, 96 eliminated). The 156 successful and 48 intentionally blocked tasks have identical outcomes in every arm. Blocked scenarios contain duplicate targets, revoked permission, a wrong app or loading. These are safe stops, not successful task completions. No category used more planner requests with the candidate. On the 36 known, alternative and reordered paths, planner requests dropped by 50%.

Learning cost: 6 successful exercises, 24 planner requests, 6 distinct confirmed routes, 16,384 bytes on disk. Training was cold (no preloaded example path); exercise tasks may see prior learned paths. If exercises are additional work rather than normal use, include their 24 planner requests: 588 + 24 = 612 versus 684 (10.53% net savings).

## Per scenario type (12 each)

| Scenario | Correct (both arms) | Disabled calls | Trained calls | Local taps | Fallbacks |
|---|---:|---:|---:|---:|---:|
| alternative | 12/12 | 48 | 24 | 24 | 0 |
| app_swap | 0/12 | 24 | 24 | 0 | 12 |
| changed_last | 12/12 | 48 | 36 | 12 | 12 |
| changed_marker | 12/12 | 48 | 48 | 0 | 12 |
| changed_middle | 12/12 | 48 | 48 | 0 | 12 |
| different_goal | 12/12 | 48 | 48 | 0 | 0 |
| duplicate | 0/12 | 24 | 24 | 0 | 12 |
| early | 12/12 | 24 | 24 | 0 | 0 |
| early_after_second | 12/12 | 36 | 24 | 12 | 0 |
| known | 12/12 | 48 | 24 | 24 | 0 |
| loading | 0/12 | 24 | 24 | 0 | 12 |
| new_version | 12/12 | 48 | 48 | 0 | 0 |
| other_profile | 12/12 | 48 | 48 | 0 | 0 |
| permission | 0/12 | 24 | 24 | 0 | 12 |
| permuted | 12/12 | 48 | 24 | 24 | 0 |
| unknown_app | 12/12 | 48 | 48 | 0 | 0 |
| window | 12/12 | 48 | 48 | 0 | 12 |

## Scale and prompt cost

At 100,000 deliberately injected unrelated full routes (300,000 transitions), indexed lookups were identical. Before: p50 15.1 µs, p95 93.53 µs. After: p50 15.41 µs, p95 192.63 µs. Warm 1,000 lookups per condition, 6,840,320 bytes on disk. The artificial stress fixture bypasses the normal 64-route cap; production does not store 100,000 routes. The tail latency increased in this run; machine scheduling and cache state make timings variable. No latency threshold is imposed on correctness tests. The route summary max is 100 UTF-8 bytes, under 384; the 412-byte max includes added instruction, JSON field names, route combination and schema (not the full real API envelope). Local p50/p95 above combine hint lookup and guarded local dispatch calls, excluding network/model time.

## Verification

- `python tools/test_learned_routes.py`: **49/49** new tests passed, including 204 paired scenarios, 100,000 unrelated routes, route expiry mid-task, failed storage rollback, private identity, delayed receipts, changed app/profile/version, alternative pruning, independent outcome and STOP at seven boundaries and during a cooperative in-flight actuator.
- `python tools/test_menu_index.py`: 29/29 passed.
- `python tools/test_menu_index.py --scale`: 100,005 existing-index edges, 58 route-summary bytes; unchanged original experiment.
- `python tools/test_menus.py`: passed.
- `python tools/check_offline.py`: 57/57 passed with a temporary executor-only bin directory containing `python`, `python3`, `sh` and `sleep` symlinks. The unmodified default executor failed the existing shell test because its Python bin directory lacks `sh`; system Python alone lacked `python`. The compatibility shim was not added to the repo and does not change tests or runtime.

The candidate is deliberately narrow: exact three-tap, navigation-only runs, a fixed structural vocabulary, no arbitrary app UI, no automatic writes, no memory-based completion, no full graph of Android apps. Model request savings on these synthetic fixtures are **not** actual model speedup. Work still needed: trusted Android identity/receipt adapter, production STOP and permission integration, independent real outcome verifier and paired real Codex/device measurements.
