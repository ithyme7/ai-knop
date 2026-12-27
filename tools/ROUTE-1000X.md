# 1000× stretch objective: Java route kernel and acceptance gate

User changed the stretch target from 20× to 1,000×. Keep 20× as the first end-to-end milestone. A 25 s full task requires 25 ms at 1,000×; one real UI paint, launch, scan or model request can exceed that entire budget. No claim is made that this target is feasible on a representative Android workload. Do not remove fresh evidence, privacy, user control, or STOP checks for timing.

## New portable Java reference

`tools/route20x/java/RouteKernel.java` is an isolated Java 8 source/target prototype, not Android integration. It uses precompiled immutable suffix groups at a bounded 64-witness capacity. Its hot lookup avoids per-call list construction; expiry and ambiguity fall back to bounded live filtering. Learning stores only closed navigation codes, numeric structural masks, and trusted local scope (app/profile/version). Actual accepted receipts and a separate proof with matching task token and contributing ticks are required before learning. No text, data content, coordinates, cached answer, API, or app permission is added.

The owner serializes its own STOP, route invalidation, starting a task, and the final scan+actuation. Each permit is single-use, bound to the task and current structural source, and consumes before the final scan. A reordered frame requires re-deriving control indices. A changed scope, window, tick, generation, duplicate/unknown controls, permission or read-only flag fails closed. An uncertain actuator exception never auto-retries. A separate actual receipt is needed before advancing on a causal next frame. Evidence is sent to the independent verifier, not treated as completion. Whole witnessed variants prune only on actual observations. No production trust is inferred from this pure JVM owner lock.

## Local validation

From repository root:

```sh
sh tools/route20x/java/run.sh --bench
cd tools
python -m unittest route20x.test_continuation route20x.test_replay route20x.test_score route20x.test_phase_budget
```

21 Java tests and 35 Python route20x tests passed in this executor. The previous 47 adaptive and 49 learned-route tests passed in the first tranche. The executor supplies the OpenJDK 21 compiler module but not a full javac launcher/Java 8 API signature bundle. Compiled with `-source 8 -target 8`, not a certified Android SDK or Java 8 runtime build.

Matched JVM lookup benchmark (same scope, expiry, suffix, ambiguity and lock semantics; alternating 7 warmed trials, 200,000 calls per trial):

| Witnesses | Linear reference | Indexed | Speedup |
|---|---:|---:|---:|
| 1 | 43.9 ns | 15.9 ns | 2.76× |
| 16 | 115.5 ns | 19.4 ns | 5.96× |
| 64 | 352.0 ns | 21.2 ns | 16.61× |

Prior run at 64: 517.8 → 39.3 ns (13.19×). These are actual local JVM timings and vary with scheduling/JIT. The older Python prototype recorded 48,144 ns per lookup with 64 witnesses; comparing that raw number with 21.2 ns gives a nominal ratio >1,000×, but the implementations, runtimes and timing harnesses differ. **That arithmetic is not the accepted paired benchmark, nor a 1,000× task speedup.** Do not present it as one.

## Required 10.6 integration contract (owner review)

The frozen source reference is `experiment/menu-index` commit `d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3` (manifest 10.6). Match handset APK and Termux config to this reference before measurement. Do not alter the installed app from this branch.

- A trusted explicit named read-only route must come from the full command grammar/approved app scope (e.g. vetted use of `ReflexPath`), not a model's raw text or app content. It must preserve every user constraint, and abstain for unknown or complex goals.
- Construct a Frame from the full pre-cap unique controls only after the actual `LiveScreen.lookaheadMenu()` and existing privacy/scope/permission checks. Unknown or duplicate structural elements, content surfaces, WebViews, loading, arbitrary text, write controls or untrusted screen provenance must disable the route. Trusted Android owner assigns opaque app/profile/install-version codes; this prototype does not implement that assignment or durable storage.
- The real final scanner/actuator runs under the UI owner's existing `StopGate`, task lease, permission check, and `LiveAgent.executeChecked` rules. Do not treat the Java synchronized block as a substitute for the physical STOP gate. No worker may dispatch independently. The final accepted action must come from the actual Android operation; do not simulate receipt success. Never call slow/external work under the production STOP critical section; asynchronous scan must finish before the short final validated dispatch gate. If an event changes the source during scan, abstain.
- Read-only scope, proof and permission remain independently evaluated. For general content, continue to Codex for evidence. No cached result, arbitrary write/confirmation, or new local app choice. On fallback hand the real current frame to the normal planner, not the old frame.
- Preserve the existing route disable/erase setting, expiry, STOP, correction and concurrent-session revocation. A real durable owner-only store, device provenance and physical tests remain unimplemented; do not ship this prototype as-is.

## 1,000× gate using real device observations

The existing paired acceptance tool now supports both targets without changing its prior 20× default:

```sh
cd tools
python -m route20x.score manifest.json baseline.json candidate.json --target 1000
python -m route20x.phase_budget --target 1000 --cold /path/to/cold.json --warm /path/to/warm.json
```

Synthetic data cannot pass. The gate checks paired real Android provenance, independent expected outcomes, hazards, at least 100 cold and 100 warm samples, and nonregressing p95 by group. The result also reports the 20× milestone. Actual underlying API calls and full submission-to-verified-result time must be measured independently; the phase tool gives only an optimistic bound on recorded intervals.

Next step: use real cold/warm timing breakdowns to compute the minimum fixed UI/model/transport fraction. If irreducible phases exceed 0.1% of the baseline, a 1,000× complete-task improvement cannot be achieved merely by eliminating planner latency. The realistic next design is bounded local execution for exact tasks and event-driven stabilization for app transitions; actual results require a dedicated device measurement.

**Independent measurement update:** `route20x.score` no longer sets acceptance flags based on self-reported Android labels. Use the separately signed conservative end-to-end gate described in `tools/ROUTE-1000X-MEASUREMENT.md`. This is a measurement protocol, not a measured result.

**Local full-replay update:** the bounded variant mask avoids temporary matching lists during each checked step. The new matched prior-kernel JVM benchmark at 64 witnesses recorded 567.8 → 289.1 ns for a complete synthetic three-step replay (1.96×, repeat 1.92×) and 1544 → 296 allocated bytes/replay. These results are local only and do not compound with lookup ratios or certify end-to-end speed. See `tools/ROUTE-1000X-REPLAY.md`.

**Single-task lookahead experiment:** the isolated six-step forecast reduced scripted planner requests from 92 to 64 on 28 stable menu fixtures, but increased requests from 85 to 124 on 20 change/ineligible controls (all 48 correct in both arms). Aggregate 177 → 188 is a regression. The patch remains experimental and must not be installed as an optimization. See `tools/ROUTE-1000X-LONG-CHAIN.md` for the paired runner and rejection rationale.

**Adaptive single-task follow-up:** a strictly gated new model replan with a permanent two-step downgrade, plus a long-only ambiguity guard, reduced scripted decisions 177 → 149 on the prior 48-case suite and 2814 → 2570 on a position-varied 434-case stress matrix, all correct for baseline and adaptive arms. Fixed six failed 24 deliberately wrong extra-prediction cases. Adaptive still regresses on 64 stress cases; the 10 original repository fixtures showed zero gain. No real model/device calls or timings. See `tools/ROUTE-1000X-ADAPTIVE-CHAIN.md`; keep both patches isolated.

**Initial bootstrap overlap (separate patch, not combined):** default-off Live-only metadata preflight overlaps the existing initialize/model-list handshake with the app-opening/scanning lead without a task prompt or thread. With an explicitly injected 100 ms model-list delay and 250 ms prep lead, matched local fake-stdio thread-ready medians were 132.23 → 26.80 ms (4.93×), repeat 127.63 → 26.27 ms (4.86×); cold/short-lead results were mixed. Including the same lead the mock bootstrap is only about 1.38×. This is not a real model, network or device measurement, nor a per-decision or end-to-end speed claim. See `tools/ROUTE-1000X-WARM-PREFLIGHT.md`.

**Acknowledged text-evidence wire experiment (separate and default-off):** exact per-turn row snapshots and an authenticated-call acknowledgment allow unchanged old evidence rows to be omitted, while actual context reset/recovery resends the full original goal. Seven alternating scripted-host replays produced deterministic 1,794,801 → 1,662,935 UTF-8 bytes (-7.35%) on 354 packets; candidate reconstruction 354/354 vs baseline 315/354 on designed memory-loss and history-mutation counterexamples (not real task failures). Visual bytes unchanged; median paired local adapter overhead +34 µs/packet. Actual model tokens, latency/correctness and device results remain unmeasured. See `tools/ROUTE-1000X-EVIDENCE-WIRE.md`.
