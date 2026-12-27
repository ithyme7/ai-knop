# Exact current-viewport submission (layered experiment)

**No Java compilation, real model call, device run, APK build/installation
or latency measurement was performed for this extension.** The previous
exact-read experiment demonstrated correct *scripted* local proofs after
the approved runner started. This isolated follow-up aims at eliminating
potential model-based routing before that runner, but neither a real
model-call reduction nor a 20×/1000× full-task speedup has been established.
Do not enable it in an installed build on the basis of these checks.

## Source change

Apply on the exact frozen 10.6 source commit
`d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3` **after**
`tools/route20x/exact-read/exact-read.patch`. Other Android experiments
(e.g. arrival wake and structural route runner) are not combined.
`Controls` still constructs `new LiveAgent(this)`, whose constructor
defaults false. No normal application option, model reply or app content
can enable the experiment.

The earlier local read proof was downstream of app selection. The stock
`Companion.submit` may go through normal routing if a literal current-read
goal is not recognized, and `LivePanel` uses name matching and can offer
model planning. The actual path depends on the command and settings; no
actual baseline inference count is assumed here.

- Intercept **only** the documented fresh IME/arrow/microphone user entry
  in `Companion.submit`, after existing STOP and history handling and before
  open-ended model routing, when enabled, ready, direct, linked, in WRITE
  mode, not active/closing, no follow-up/prior/attachment/task, raw text
  identical to submitted text, and `ExactViewportRead.parse` accepts the
  entire goal. Thus a normalized multiline or addressed variation, a
  previous-context request or a model suggestion does not gain access to
  the new entry. Ordinary unsupported requests keep their old route.
- Resolve the **actual current app** on the existing local catalogue
  worker. Preserve the full eligible app catalogue and original
  `DirectAccess.allows/task/ordinary` checks, label/package uniqueness,
  and ready/linked permission. Do not equate Android package alone with a
  new grant. No inference-based app recommendation or different-app
  selection for this exact entry. If the desired current app is no
  longer eligible, stop; if direct approval does not cover it, retain the
  explicit task/Start panel and ordinary consent.
- Bind the original window and package at submission; revalidate before
  app resolution completion, automatic arm, explicit Start, and the
  delayed initial runner scan. Do not retarget a changed foreground or
  silently substitute another app. The original owner/STOP and task
  entry methods are still used. The existing `armDirect` cancellation
  grace is unchanged. For exact entry, automatic image-if-needed
  escalation from a guessed app name is disabled. User-selected
  image/voice/calm modes and later ordinary fallback remain subject to
  the existing permissions and controls.
- No changes to the earlier exact proof parser/full privacy scan, two
  independent observations and fallback checks. If local evidence is
  insufficient, the ordinary approved agent remains responsible; it may
  require decisions, extra scans and normal approved sharing. Do not
  present this as offline/disconnected operation: `ModelLink.live()`
  is still a prerequisite. Selection by the user or already-approved
  direct access is not model consent.

This experiment removes the *possibility* of using model-based app
selection on this specific direct entry path. It does not claim that
every successful baseline request used such a model round, and it does
not remove the physical screen/STOP/permission checks. Several extra
foreground checks are deliberate; they can cost time, especially on
fallback or stale windows. App catalogue enumeration, user confirmation,
actual scan cost and model response time remain unmeasured.

## Conditional source-level latency floor

In the pinned `Controls.armDirect`, an automatic direct start with the
existing all-apps permission and no image label waits 160 ms; other
automatic starts wait 320 ms. In the unchanged initial `LiveAgent` start,
normal preview waits another 60 ms before the first observation. These
are sequential user-control/schedule intervals for this route, not
device measurements, and exclude catalogue, capture, scans, foreground
checks, display, model and any user confirmation.

For an eligible automatic noncalm task that uses both existing timers,
the optimistic scheduled lower bound is therefore 220 ms (380 ms in the
other automatic arm). A *hypothetical* 25 s exact baseline cannot yield a
1000× speedup on this path with the timers intact: 25,000/220 ≈ 113.6×
before any other work. Even the bare timers require ≥220 seconds of
baseline time for 1000×. This arithmetic is conditional on the path,
not a measured S24 Ultra floor or universal impossibility claim.
Do not remove the user's cancellation window or weaken privacy,
freshness, correctness, STOP or consent to improve a ratio.

## Validation and reproduction

During the executor outage the exact pinned source files were fetched
through the repository connector. A strict in-memory unified-patch
application verified every old context line of the prior patch and
extension, then reapplied the final extension. Source-string checks
verified 30 selected wiring/default-off/ownership conditions.
The exact two language-common boolean expressions in the new pure Java
gate were evaluated in a JavaScript isolate: all 256 fresh-entry
combinations (one accepted) and 128 current-window combinations (three
accepted). These tests are truth-table checks, not Java compilation, UI
simulation or model behavior. The final patch was context-checked again
after disabling automatic image-if-needed escalation.

When an executor is available:

```sh
python tools/route20x/exact-entry/compare_exact_entry.py /path/to/10.6/git/checkout \
  --android-jar /path/to/android-35/android.jar
```

The proposed compile-only runner archives the exact pinned sources,
applies both patches in a temporary directory, checks owner wiring,
compiles all sources against the supplied API stub jar, then runs the
actual Java truth-table test twice. This runner, Java source, Android
integration and full portable regression suite have **not** been executed
for this extension because the shell executor disconnected. Test them
before combining or activating anything. The earlier exact-read test
results belong to the earlier patch only, not this extension.

Raw offline report:
[`entry-source-audit.json`](route20x/exact-entry/results/entry-source-audit.json).
Next valid evidence is a compile/regression run, followed by matched
full-submission-to-visible-result device trials including failures and
fallbacks. Keep real upstream calls, cold/warm outcomes and physical
timing distinct from boolean checks and scripted boundary counts.

**Later hosted validation:** [run 3](ROUTE-1000X-CI.md) subsequently passed the Node CLI/digest checks, layered Java compilation and portable regressions, and unsigned fixture packaging. The historical offline findings above are preserved. No device or model was run and no actual speedup was measured.
