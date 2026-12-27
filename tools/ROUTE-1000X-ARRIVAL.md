# Event-assisted foreground arrival (isolated Android experiment)

**No device run, measured Android latency, actual model call, or demonstrated
20×/1000× task speedup.** This patch is a separate compile-only experiment
against Android 10.6 source commit
`d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3`, not the live installation,
main, the separately developed perception branch, or a combined production
candidate.

## What was attempted

In the frozen LiveAgent, an accepted `switchApp` first waits 70 ms (540 ms
in calm mode), then checks the actual foreground app repeatedly at the
existing 55/110/180/300 ms backoffs, with at most 24 normal checks. It then
waits 80/145/330 ms for stabilization before the normal observation.
Faster model calls and local route replay cannot eliminate this wait.

The optional experiment uses the existing Android window-state notification
as a **hint to check**, never as a receipt. It is intentionally limited to an
accepted ordinary app switch on the approved direct-navigation task path,
without prior context or dedicated page reading, when the destination differs
from the current package. Calm, watch, fast/direct-intent, search, preview,
permission and result controls keep their normal timing. The existing
`new LiveAgent(this)` constructor is unchanged in the production source and
selects false in the disposable patch; no Android observation or model
output can choose true.

- The original poll stays scheduled at exactly the normal time and with
  unchanged attempt budget unless early confirmation actually succeeds.
- At most a single optional check pair per accepted launch, in the existing
  ordinary main-handler queue, no async display-barrier bypass. Require a
  same-package, nonnegative-window, nonfuture current-launch event and enough
  remaining gap.
- The first check, after a 20 ms notification delay, requires the actual
  focused/active app window, expected ID, approved package, ordinary/default
  display, no password focus, valid layout and STOP. It calculates geometry
  transactionally without pinning. An unsuccessful early check or first
  read-only sample cannot mutate the existing target state.
- Wait the **full original stabilization time from that actual sample**, not
  the event. A matching content/scroll/click notification or another
  foreground/window transition invalidates early confirmation; keep the
  original poll. At the second check, independently repeat all real window
  guards and only then bind the exact window. Usual observe/settle, full
  inspect/privacy, task generation, preview, fresh-target, and actuation/STOP
  checks still apply. No event invokes a gesture, grants access or establishes
  task completion. Nothing is persisted or sent to the model.
- Current-launch foreground-check cost high-water only: if unknown or more
  than 40 ms, do not attempt extra checks; otherwise reserve estimated cost
  for both reads and a minimum 20 ms benefit. Recalculate after the first
  optional read. Unexpectedly slow Binder calls can still overrun an estimate;
  there is no hard IPC bound. The threshold is an experimental parameter,
  not a measured S24 Ultra latency or a safe deployment setting.
- STOP, pause or owner replacement removes both pending jobs; old callbacks
  are identity-guarded. Owner/tag, mode, task turn limit, direct permission
  and STOP are rechecked before either optional read and before continuation.

## Reproduction

```sh
python tools/route20x/arrival/compare_arrival.py /path/to/ai-knop-checkout
# Optional full compile, no APK/sign/install or service start:
python tools/route20x/arrival/compare_arrival.py /path/to/ai-knop-checkout --android-jar /path/to/android.jar
```

The runner archives the exact reference to a temporary directory, validates
source hashes including the original backoff function, applies only the
experiment patch, checks the wiring, runs two identical virtual replays, and
extracts the actual frozen and patched Java window methods into a synthetic
Android guard fixture. The optional compilation only uses the API stub jar;
the two known wildcard import collisions are corrected in the temporary
tree only. No production source is changed by the PR.

## Uniform synthetic readiness sweep (not measured time)

Each row below uses 801 readiness times from 0 to 4,000 ms in steps of 5 ms,
with the same scripted foreground windows and identical normal-poll schedule
in both arms. Costs and event delivery delays are **injected virtual clock
intervals**. The metric ends at the *opportunity for the first new screen
scan*, not when the app is actually inspected, a model decides, or a task
ends. It excludes actual binder/device costs, task/UI work and even the
real scan duration. It is not a sampled app population.

| Existing settle | Injected read | Injected event delay | Avg baseline virtual ms | Avg candidate virtual ms | Improved/801 | Max virtual gain |
|---:|---:|---:|---:|---:|---:|---:|
| 80 ms | 0 ms | 0 ms | 2,201.82 | 2,117.77 | 375 | 275 ms |
| 80 ms | 0 ms | 40 ms | 2,201.82 | 2,146.56 | 271 | 235 ms |
| 80 ms | 10 ms | 0 ms | 2,203.36 | 2,137.07 | 296 | 265 ms |
| 80 ms | 40 ms | 40 ms | 2,209.01 | 2,193.24 | 75 | 195 ms |
| 80 ms | 120 ms | 0 ms | 2,232.38 | 2,232.38 | 0 | 0 ms |
| 145 ms | 0 ms | 0 ms | 2,266.82 | 2,209.96 | 207 | 275 ms |
| 145 ms | 10 ms | 40 ms | 2,268.36 | 2,246.39 | 88 | 225 ms |
| 145 ms | 40 ms | 40 ms | 2,274.01 | 2,274.01 | 0 | 0 ms |

The full 16-condition matrix is in
`tools/route20x/arrival/results/arrival-virtual.json`. All 12,816
constant-injected-cost pairs reached the expected synthetic scan opportunity;
1,959 earlier, 10,857 equal, zero later. **These are not equivalent to
12,816 successful Android tasks.** There were 150,868 → 152,827 foreground
checks in the artificial matrix, a 1.30% increase. The best group mean
improvement is 3.82% of just this phase, not the whole task. Uniform
readiness times and instantaneous check cost are constructed conditions.
An earlier prototype without the cost gate regressed 32 cases in each of
two 120 ms/80 ms-settle conditions (maximum virtual regression 20 ms);
the cost gate abstains in those conditions. This is a local design
comparison, not proof of no regressions on the handset. In a separate
control, a suddenly injected 350 ms first sample overruns the normal
deadline by 70 virtual ms; the second sample is dropped, the original
poll runs once. An unexpected slow read can therefore still hurt latency.

## Validation and deployment limits

- 24 cancellation, event-filter, cost, stale callback, transient splash,
  failed probe/storm and owner queue controls, plus 12,816 paired stable
  synthetic readiness scenarios. Two deterministic replays agree.
- 88 ordinary-window behavior comparisons (including existing failure
  state changes) on the exact extracted 10.6 and patched methods, plus 22
  early guard cases and invalid arguments. In the synthetic fixture all
  ordinary return/state pairs match; unsuccessful speculative binding and
  read-only sampling retain old state.
- The frozen portable regression suite on the disposable patched source passed 57/57 (with the same temporary python/python3/sh/sleep path shim as prior experiments).
- 20 source wiring checks and 163 compiled Android source classes with
  Java 8 source/target against an Android API stub jar, not a real Android
  run or certified APK build.

Cannot assume accessibility notification order, availability, binder
latency, display redraws, window-ID stability, or physical STOP behavior
from these fixtures. Two samples and event invalidation do not prove
continuous visibility between reads; the normal full observation still
must verify. The feature can add foreground queries and might contend
with UI traversal. Keep default-off until independently checked on a
real device. Do not combine numerical ratios with previous route/model
microbenchmarks. The end-to-end attestation gate remains the sole
criterion for the 20× and 1000× milestones.
