# Android 10.6 integration seam (isolated; disabled)

The Java reference kernel now has a compile-checked adapter against the actual 10.6 Android source, pinned to `d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3`. It remains under `tools/route20x/android/`: no `ai-knop/`, APK or installed phone change. This is a feasibility check, not an activated feature or timing claim.

## Findings from the real source

- 10.6 already has a normal UI-thread `ReceiptClock` wake-up on a matching accessibility redraw and an 8 ms fallback (`ReflexPath.CHECK_AFTER`). Skipping the redraw barrier is unsafe; the baseline comment reports 59 retries in 74 earlier steps when using async handler scheduling. Do not count this existing optimization again.
- `LiveScreen.lookaheadMenu()` requires a complete, small, plain menu with strict option/provenance checks. `addGeneral` also appends a synthetic Back row and sometimes a synthetic Search row. Rejecting every non-navigation row would therefore make the adapter abstain on ordinary menus. The new mapper recognizes only those exact trailing generated rows (no actual control/origin/box/action), while rejecting unknown/duplicate/unsafe or physical non-navigation controls. Only actual unique closed-codebook navigation rows can appear in the mask; local one-based indices map back to the full live hit list.
- 10.6 already has asynchronous inspection, verified lookahead, and a warm model connection. More aggressive polling or a new connection cache is not assumed to be a speedup. The promising savings are model calls eliminated by independently confirmed exact navigation, subject to the existing scan/dispatch costs.

## Adapter contract

`RouteKernelBridge` binds an existing exact `ReflexPath` open-page intent to the approved app, current window/bounds, fresh full `LiveScreen` instances, checked scope and a task generation. It returns an ordinary verified `Live.Decision` with a separate visible landmark, without requesting permissions or performing Android actions itself. It has no production caller.

A future owner integration must provide all these real hooks:

1. `LiveAgent.startNavigation` / `reflex`: only for explicitly approved single-app, single named open-page goals. Obtain verified app/profile/install-version scope from the UI owner; app package alone is inadequate. No durable implementation is present. If provenance cannot be verified, stay off.
2. Before ordinary model fallback, offer the bridge only a current full `inspect` result. Run the existing decision, privacy, user-control, mode and model-connection checks. Do not reuse raw content, cached answers or a previous task's goal.
3. In `executeChecked`, after `sameLookaheadMenu`, full fresh asynchronous inspection, current task/STOP check and `run.reserve`, supply **only** the existing reserved `nav` action callback. Preserve `ModelLink.live()`, permission checks, existing action/turn budgets, event/epoch invalidation and all normal rejection paths. A missing, changed or stale source or rejected action must return to the ordinary planner. Never issue a second physical action to compensate for an uncertain receipt.
4. After the usual receipt/redraw clock and actual fresh observation in `observe`, advance the accepted receipt. Merely receiving an event is not evidence; a meaningful changed stable frame is required. Only the exact named destination's independent heading check after the accepted named action can propose terminal evidence. `finish` must independently verify success before publishing training. A successful bridge look-up is not task completion.
5. Revoke the bridge synchronously with `stop`, `dropPath`, task or app changes, correction, route-disable/erase and other lease invalidations. Keep the existing UI owner STOP gate; a portable kernel lock is not physical STOP verification. Keep the bridge off for any unbound hook.

## Build and tests

From the repository root with a local clone containing the pinned ref and an Android 35 API jar:

```sh
sh tools/route20x/android/check_android.sh /path/to/ai-knop /path/to/android.jar
```

This archives the pinned sources into an isolated temporary directory, verifies version 10.6, copies the bridge there, and compiles with Java 8 source/target. The checked local API jar had SHA-256 `60be6880d7b2b526d654460d4ce6fa81bf23efaa28b02d901d0b63a01ccf4671`. The complete API jar exposed two ambiguous baseline `InputFilter` references; the script disambiguates only the temporary copies. It does not modify the source clone, build/sign/install an APK, or start an Android service. On the executor: 188 class files compiled, 14 structural row checks and 21 pure kernel tests passed. These checks do not execute Android stubs, validate a device scope provider, or prove physical STOP.

On the frozen 100-commit branch snapshot, the 57 existing portable suites initially passed 56/57; the shell suite assumed a Termux-style bin directory alongside Python, missing in this Linux executor. It passed separately with a disposable directory of symlinks to the installed Python, sh and sleep binaries (no repository changes). The joint new route20x + existing menu-index/menu unit invocation also passed 64 tests; the separate adaptive and learned route runners passed 47 and 49 tests. These are isolated synthetic regressions, not runtime integration or hardware validation.

## Remaining gate

The scope/provenance provider and actual runner hooks still need an owner-reviewed implementation, then actual paired target-device measurements of warm/cold tasks, independent destination/content correctness, STOP under load, and app/profile invalidation. The existing trace starts within the runner, not necessarily at user submission. Capture the full submission-to-visible-verified-result interval before scoring. A 1000× goal is not proven by a compile, a local lookup time, or a simulated omitted decision. No 20× or 1000× end-to-end claim is made here.

**Follow-up:** `tools/ROUTE-1000X-RUNNER.md` describes the isolated runner wiring patch, now applied by the compile script only to its temporary source copy. The stock runner still has no verified scope provider; no production activation is implied.
