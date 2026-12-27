# Experimental runner hooks — pinned 10.6, default off

This tranche connects the Java bridge to the actual 10.6 runner **in a disposable source patch**, not in the production Android tree. The patch `tools/route20x/android/runner-hooks.patch` applies only to the exact pinned ref `d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3`. Both this ref and the preceding 100-commit branch have identical `ai-knop/` and `termux/` trees. No Android app has been built, signed, installed or activated. The stock `Controls` constructor still passes **no scope provider**, and therefore instantiates no experiment. No new setting claims to enable it.

## Checked owner integration

- The lane starts only for an ordinary, approved single app and an exact named open-page request recognized by the existing user-command grammar. It abstains for a directly visible (already fast) destination, ambiguous destination, reading/scroll, previous-context, clarification, manual review, private/shared masks, unsupported structure, changing permissions, lost model link, or missing trusted scope. It will not train when a separate user confirmation is needed.
- The owner binds a lane to the actual `Live.Run`, its epoch, STOP epoch, vision mode and route erase revision. A proof provider must still establish app, actual profile and installation/version identity of the observed window; it is **not implemented**. Public 10.6 window/package fields alone do not prove this. Never substitute a package hash or the current process's Android user ID for the observed app's profile.
- Source scan and repeat-check run through the baseline `respond` and `executeChecked` code. A distinct internal decision flag is not accepted from Termux. The existing `sameLookaheadMenu`, fresh hit, existing decision authorization, protected STOP bounds, model-link, task limits and `run.reserve` all precede dispatch. The final callback can call only the original reserved physical navigation action. It cannot fall through to the ordinary action switch if the experimental permit becomes stale. No extra scan or unbounded work is added under the kernel's lock.
- A no-attempt rejection recovers from a real fresh scan. If the callback was invoked and Android's effect cannot be confirmed, the runner stops rather than trying the same physical action again. Accepted ordinary nav can train only after normal successful Android dispatch, not from a predicted path.
- After an accepted action, a complete fresh frame from the normal observation path must prove causal change. A separate instance of the existing `ReflexPath` exact-goal program records the actual accepted named destination receipt. It must independently accept the visible heading before any training publish or local finish. A bridge recommendation or model's own claim is not task evidence.
- Clear/disable or app-consent change invalidates a numeric revision and clears the in-process memory at the owner; pending candidate decisions cannot fall through. STOP, pause, edit, recovery, app switching, correction and scope loss revoke the experimental lease. No background route execution or disk persistence is added.

## Reproduce isolated checks

```sh
sh tools/route20x/android/check_android.sh /path/to/ai-knop-checkout /path/to/android.jar
sh tools/route20x/android/run_fixtures.sh
```

The first command archives the pinned sources, checks then applies the patch to a temporary copy, compiles the patched Android sources and bridge with the API 35 jar, and runs tests. The default executable runner remains unchanged. The second runs the **actual bridge and kernel with deliberately minimal host test doubles**; it is not an Android emulator or a substitute for the production grammar, scanner or STOP testing.

- 188 class files compiled against the same Android 35 API jar as the preceding tranche; temporary InputFilter qualifications as before.
- 21 JVM kernel tests, 14 structural row checks, 53 bridge fixture assertions.
- 8 pinned-source wiring/mutation checks for default-off, native guards, no stale ordinary dispatch, independent evidence and erasure.
- The full existing portable regression runner passed 57/57 against the final patched disposable snapshot with a temporary Termux-style bin shim (no changes to repo/runtime binaries). These checks do not run the real Android candidate.
- A fixture trains on three accepted structural transitions and an independently authorized terminal witness, then replays all three without a new planner call *in the fixture*. This is synthetic and creates no measurement of model latency or Android execution.
- The actual scope provider, physical Android gate and profile changes, timing and complete UI result are untested. Do not activate this lane based only on these tests.

## Physical/timing constraint specific to this candidate

The original runner preserves a normal `delay(PREVIEW,60,...)` before initial inspection or opening. The candidate preserves it, plus the 18 ms preview on quick structural steps and the fresh preflight; redraw can beat the 8 ms fallback, not the physical render path. Since the initial runner delay alone is 60 ms, a candidate task using this path cannot finish in 25 ms (which is needed for 1000× from 25 seconds). Even ignoring all other costs, that source-level bound would be at most 25,000/60 ≈ 416.7× for that hypothetical baseline. For a 1000× result with this delay unchanged the same measured baseline task must be at least 60 seconds, and actual other phases lower the ceiling further. This is a conditional source-derived schedule bound, not a measured S24 Ultra floor or an independent claim of infeasibility for every architecture.

Keep 20× and 1000× scoring separate from local lookup/microbenchmarks. Next: establish trusted profile/version provenance, paired cold/warm fixture and target-device tests, and measure submission-to-rendered-verified-result rather than just the in-run clock. Do not eliminate the user's existing confirmation, STOP, freshness or integrity checks to make the ratio larger.
