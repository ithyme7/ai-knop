# Ultra-fast perception & recovery — draft integration report

Base: `speed/jarvis-edge` at `9485ef7e18da37c70c36090e424b7dc755bb061b` (10.9).
Branch: `feat/ultra-perception`. Only perception/recovery, tests and this report changed.
No APK, phone installation, UI, model configuration, model prompts, image consent or all-app scope changes.

## Implementation and guard boundaries

| Area | Change relative to 10.9 | Verification / remaining uncertainty |
|---|---|---|
| Complete tree traversal | Reuse exact string classifications in a bounded traversal-local cache, cache negative navigation classifications for accepted labels, and avoid repeated private checks of identical normalized strings. Index ASCII navigation words while preserving the original Unicode fallback. | Paired text classification benchmark and exact output checks. No node or observation is cached across traversals. Unique long text still takes the full original classifier path. |
| Large lists and WebViews | Read visible node text/class once and reuse bounds for the same clickable node snapshot. Keep the 8,192-node/time guards and every privacy check, including off-option controls. | Existing fixture tests include mixed rows, large trees, dynamic results and 18 verified scrolls; no isolated Android IPC timing available. |
| Event wakeups | One matching-window/package content event can advance an incomplete/empty-page or recovery read; timer fallback remains, no extension, no event-driven dispatch or proof. Uptime is used consistently for event time. | 1,800 deterministic scheduler cases plus controller fixtures; missed, wrong, late, duplicate events and STOP tested. |
| Stable recovery | Reuse the second complete stability observation synchronously, only in current scope, same window and revision; any settle delay or observed change forces a new scan. | Full controller suite; no claim that Android delivers all events. This is not a cross-frame cache or a substitute for dispatch or result verification. |
| Partial preflight | Keep an unissued compiled step or an exact nonvisual structural navigation choice for at most two retries on missing/changed trees. Recheck original window, scope, task epoch, tick, dispatch serial, complete screen, ambiguity, node and existing policy before reserving any action. | 66 added controller assertions, including a real model-issued choice in the synthetic harness; no partial screen becomes a result. Other failures discard the choice or stop as before. |
| Superseded scans | Reject callbacks from earlier scans within the same epoch. | Full controller and STOP regression suite. |

Privacy errors remain on their existing dedicated path (two clean scans), protected fields still stop, and image pairing, final checks, approval gates, STOP and `Live.Run.reserve` remain in force. No new automatic action category. No raw screen text, personal data or images recorded. The bounded text cache is traversal-local and contains no editable field values or persisted data. Its inputs still pass the original privacy/risk predicates; equality, not just a hash, is required.

## Measurements — host, NOT Samsung S24 Ultra

JVM classifier microbenchmark, 1,200 seeded, six-family scenes per run (462,737 generated text inputs; traversal can stop earlier for sensitive inputs). The original branch's `Live.java` was compiled separately, original label normalization and classification were used for baseline. Same seeds and checksum `5554045750973746277`; zero classifier mismatches. Each comparison is host CPU only: **no Android accessibility IPC, screen capture, model latency or device rendering**.

| Metric | Baseline run medians (3 runs) | Final optimized (2 runs) |
|---|---:|---:|
| Median per scene (ms) | 0.7587 / 0.7912 / 0.7623 | 0.0455 / 0.0477 |
| P95 per scene (ms) | 15.5217 / 15.8893 / 15.8657 | 13.0738 / 14.5317 |
| Median of run medians (ms) | 0.7623 | 0.0466 |
| Median of run P95s (ms) | 15.8657 | 13.8028 |
| Errors / run | 0 | 0 |

~16.4x faster median classification (~93.9% less time); ~13.0% lower summary P95. The large unique-text family remains expensive (final run median 12.3002 ms, P95 20.6806 ms). Thus the <15 ms target is achieved for overall classifier P95 in the two final host runs, not for large unique-text P95 and not for the actual Android reaction. Earlier intermediate optimized runs had P95 16–24 ms; results are variable. A proposed normalization shortcut did not show a reliable benefit and was removed. These are aggregate measurements, not isolated causal estimates for each commit. No full-screen 10x claim.

### Event scheduling and recovery simulations

| Metric | 10.9 policy | New policy |
|---|---:|---:|
| 1,800 varied virtual scheduling cases, median scheduled wait | 390 ms | 390 ms |
| P95 scheduled wait | 1,550 ms | 1,550 ms |
| Eligible earlier event wakes | 0 for partial recovery | 418 |
| Scheduler invariant errors | 0 | 0 |
| 1,200 policy-level journeys: expected successful result | 840/1,200 | 840/1,200 |
| Normal recovery subset | 360/360 | 360/360 |
| Simulated model requests | 2,040 | 1,560 |
| Outcome mismatch / extra dispatch / extra model call | — | 0 |

The 360 non-success journeys intentionally include lost scope, STOP or missing proof. These are deterministic models of the policy, not measurements of actual remote Codex calls. Normal recovery uses the same original full validation; no more than one dispatch per journey; an accepted action never implies success. Baseline recovery delay/call counts modeled from 10.9 (noncompiled choice discarded on partial); controller tests below additionally run the actual classes.

### Existing system regressions (synthetic Android / Termux)

- `tools/check.py`: 38/38 existing offline suites and the additional five initial test modules passed on both branches. A disposable Python environment with `sh` and `python` resolved existing Termux-style executable assumptions.
- `check_live_runner.py`: baseline 6,822 assertions passed; candidate 6,888 passed (66 added retained-decision checks). Existing 100-action reflex fixture unchanged: 2,561 ms virtual clock, zero model calls. This is not a physical 100-click measurement.
- `check_live_runner.py --itinerary`: both branches 62 actions + 63 observations, 3 apps, 1,001 characters, zero model calls, zero signal gaps; host session median/P95 0.991/3.997 ms baseline vs 0.988/4.604 ms candidate (P95 regression on this fixture); long list 18 scrolls, 19 observations, 4,206 ms virtual clock both. No claim of faster end-to-end route performance.
- Full Java source type-check passed against the available Android-35 stub jar using Java 8 source/target. That jar exposes an ambiguous `android.view.InputFilter` absent from the intended public SDK; only the disposable compilation copies qualified `android.text.InputFilter` in two unchanged UI classes on both branches. No UI source was modified in Git. No release APK built.

Reproduce using the existing `python3 tools/check.py --android-jar /path/to/official/android.jar` workflow and the three new JVM tests `TestPerception`, `TestRecoveryWake`, `TestRecoveryJourney`. For a baseline microbenchmark, compile `TestPerception` with the original 10.9 classes and the traversal-cache helper from the first commit on this branch, before the later `Live.canShare(String, ScanText)` overload; run `java -cp classes nl.lokaal.aiknop.TestPerception baseline`. Baseline timing selects only original classifier calls; the helper is only needed for parity verification.

## Physical test acceptance (main developer)

1. On the S24 Ultra, test same APK build conditions and model settings against 10.9, same task set, alternate order, warm/cold separate. Do not compare host classifier latency to Android scan duration.
2. Record matching run signals, wall-clock median/P95 for UI scan and action-to-observation, full-scan counts, model calls, result-verification failures, recovery completion and duplicate dispatches. Use only synthetic content and aggregate data.
3. Exercise large WebViews, RecyclerViews, keyboard resize, loading/blank pages, navigation reorders, no-event and event-storm cases, duplicate labels, foreign windows, password controls, STOP and pause during pending rechecks.
4. Review the P95 and real completion rates before integration. Keep the draft if any critical safety or task completion regression appears. No physical measurements were performed in this workspace; the full-screen 10x improvement and sub-15ms reaction remain unverified.
