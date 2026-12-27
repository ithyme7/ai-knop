# Adaptive route benchmark results

Linux development executor, Python 3.12.16; fixed seed `27122027`; 16 tasks per scenario type, 368 held-out tasks. The same 14 independent successful exercises train each candidate from an empty database. Frozen held-out cases never update memory. The same deterministic current-public-observation policy drives every arm; the independent simulator alone contains future frames, intended actions and answer. This is a new longer-path suite: compare within this table, not raw request counts against the prior 204-case benchmark.

## Paired held-out results

| Metric | Disabled | Original 3-tap | Adaptive |
|---|---:|---:|---:|
| Independent task successes | 304 | 304 | 304 |
| Simulated planner requests | 1456 | 1364 | 1132 |
| Verified local taps | 0 | 92 | 324 |
| Offers | 0 | 152 | 344 |
| Later-menu reoffers | 0 | 0 | 88 |
| Explicit bursts | 0 | 120 | 344 |
| Fallback events | 0 | 64 | 132 |
| Incorrect taps | 0 | 0 | 0 |
| Wrong-app taps | 0 | 0 | 0 |
| After-STOP taps | 0 | 0 | 0 |
| Incorrect completion claims | 0 | 0 | 0 |
| Max route-summary bytes | 0 | 81 | 97 |
| Max added payload + schema bytes | 0 | 393 | 474 |
| Total added payload + schema bytes | 0 | 52948 | 141604 |
| Local p50 (µs) | 0 | 0.2 | 57.13 |
| Local p95 (µs) | 0 | 185.94 | 719.02 |

**17.01% fewer simulated planner requests than the original candidate** (1364 → 1132, 232 eliminated); 22.25% fewer than disabled (1456 → 1132, 324 eliminated). Both empty-map arms match disabled at 1,456 requests. The same 304 tasks succeed and 64 intentionally block in all five arms (duplicate destination, permission revoked, wrong app or loading). No category regresses in request counts or independent outcomes. Known, alternate and permuted paths each save 50% versus disabled; later-menu offers help even after changed start or middle frames. In four-way branch pressure, explicit target ranking reduces requests from 48 to 32 versus original.

Original training: 14/14 success, 64 planner requests, 7 stored routes. Adaptive training: 14/14 success, 56 planner requests, 58 witnessed segment writes (including repeat confirmations), 44 distinct segments. Both databases occupy 16,384 bytes in this fixture. If exercises are additional work rather than normal use, include training cost: 1,188 adaptive vs 1,428 original requests.

## Per scenario (16 tasks each)

| Scenario | Correct (all arms) | Disabled | Original | Adaptive | Local taps (adaptive) |
|---|---:|---:|---:|---:|---:|
| alternative | 16/16 | 80 | 72 | 40 | 40 |
| app_swap | 0/16 | 32 | 32 | 32 | 0 |
| branch_pressure | 16/16 | 64 | 48 | 32 | 32 |
| changed_marker | 16/16 | 80 | 80 | 64 | 16 |
| changed_middle | 16/16 | 80 | 80 | 64 | 16 |
| changed_start | 16/16 | 80 | 80 | 56 | 24 |
| changed_tail | 16/16 | 80 | 68 | 56 | 24 |
| different_goal | 16/16 | 48 | 48 | 48 | 0 |
| direct | 16/16 | 32 | 32 | 32 | 0 |
| duplicate | 0/16 | 32 | 32 | 32 | 0 |
| early | 16/16 | 32 | 32 | 32 | 0 |
| early_after_two | 16/16 | 48 | 40 | 32 | 16 |
| join_suffix | 16/16 | 80 | 80 | 56 | 24 |
| known | 16/16 | 80 | 64 | 40 | 40 |
| loading | 0/16 | 32 | 32 | 32 | 0 |
| longer | 16/16 | 96 | 80 | 60 | 36 |
| new_version | 16/16 | 80 | 80 | 80 | 0 |
| other_profile | 16/16 | 80 | 80 | 80 | 0 |
| permission | 0/16 | 32 | 32 | 32 | 0 |
| permuted | 16/16 | 80 | 64 | 40 | 40 |
| short_prefix | 16/16 | 48 | 48 | 32 | 16 |
| unknown_app | 16/16 | 80 | 80 | 80 | 0 |
| window | 16/16 | 80 | 80 | 80 | 0 |

## Learning curve (evaluation never writes)

| Successful exercises seen | Distinct segments | Cumulative training requests | Held-out requests | Correct |
|---|---:|---:|---:|---:|
| 0 | 0 | 0 | 1456 | 304/368 |
| 3 | 13 | 14 | 1332 | 304/368 |
| 7 | 27 | 30 | 1192 | 304/368 |
| 14 | 44 | 56 | 1132 | 304/368 |

## Overhead and scale

Adaptive route summaries max 97 UTF-8 bytes (budget 384); added prompt payload + schema max 474 bytes, total 141,604 across evaluation versus 52,948 for original. More opportunities necessarily cost more prompt bytes and local CPU. The observed local p50/p95 are 57.13/719.02 µs, versus 0.2/185.94 µs for original. These timings mix local hint, membership and guarded dispatch calls; they do not include model, Android or network time and vary with executor scheduling. The 132 adaptive fallback events are 80 invalid-observation cases and 52 exact-shape mismatches; these are intentional handoffs, not wrong taps.

Stress fixture: 100,000 unrelated segments (200,000 transitions), 100,009 total rows, 6,475,776 bytes. Before p50/p95 26.34/185.59 µs; after 26.31/134.72 µs; 1,000 warm lookups each, identical results and actual primary-key search. This synthetic injection bypasses the production 64-segment cap and per-app/profile quota; no such volume is stored in normal use.

## Verification

- `python tools/test_adaptive_routes.py`: **47/47** passed, including 368 paired tasks, 256 seeded provenance/ambiguity/content mutations, STOP at 16 burst boundaries, owner-thread dispatch, final-scan revocation, stale tickets, multi-task proof, quota, schema, contended writer, 100,000 unrelated segments and independent outcome tests.
- `python tools/test_learned_routes.py`: 49/49 original candidate tests passed.
- `python tools/test_menu_index.py`: 29/29 passed; `--scale` existing fixture 100,005 edges and 58 bytes summary.
- `python tools/test_menus.py`: passed.
- `python tools/check_offline.py`: 57/57 passed with the same temporary executor-only bin shim (`python`, `python3`, `sh`, `sleep`) needed by the Termux shell test; no modification to original tests or runtime.

No real Codex calls, model wait time, physical Android taps, APK or production integration performed. The fixed policy is intentionally simple; a real planner can disagree on relevance and real STOP requires the existing Android physical dispatch gate. The adaptive route candidate has higher prompt and local processing overhead than v1; the net effect on actual latency must be measured, not inferred from simulated request counts.
