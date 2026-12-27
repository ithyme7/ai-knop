# Isolated six-step lookahead experiment — NOT a general speed improvement

This experiment targets planner round reduction on a single active task, without
reusing any memory between runs. The exact starting point is 10.6 commit
`d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3`. The two modified Termux
files are pinned by SHA-256 in the reproducible comparison. No Android source,
installed app, profile permissions, main branch, model credentials, or
persistent route store is changed. The patch is only applied in a temporary
copy by the test runner; do not install it as a production update.

## Hypothesis and guards

10.6 can predict two next structural choices, then check every fresh screen.
Lengthening the horizon to six can remove additional intermediate model calls.
Only offer the expanded horizon on a plain text-only menu with one selected
active app, a typed read/open outcome (or a yet-to-be-typed initial plan), and
an already visible unique passive structural landmark (Help/Info/Informatie).
Only stage after exactly one pending typed read/open outcome has been validated.
All future labels must be distinct, not yet visible, and not the current action
or the marker. The marker must be the same throughout. No more than six steps
are parsed atomically; malformed forecasts are discarded.

Every local step still uses the fresh screen's unique action and marker indices.
The existing 10.6 receipt, app, window, eligibility, progress, evidence,
navigation-limit, STOP and final Android-side revalidation remain in place.
The longer suffix additionally rejects repeated screen shapes, previously
visited navigation labels, and out-of-order future destination labels. These
checks persist even once only one or two steps remain. Early relevant evidence,
a changed window, duplicate marker or untrusted row cancels the forecast. On a
miss, the original 10.6 policy disables later speculative chains in that task
and asks the model about the actual current observation, never the stale plan.
The terminal result remains a normal model decision with existing evidence
checks. A fresh task retains no speculative state.

An Android accessibility window ID is a current window identifier, not proof
of a persistent user/profile/install identity. This experiment neither
establishes such an identity nor attempts to enumerate hidden profiles. See
the Android
[window API](https://developer.android.com/reference/android/view/accessibility/AccessibilityWindowInfo)
and [private space design](https://source.android.com/docs/security/features/private-space).

## Reproduce

From the experiment branch, with a local repository containing the pinned
commit, Python 3.12+ (or a Python version supporting tarfile data filters):

```sh
python3 tools/route20x/termux/compare_long_chain.py /path/to/ai-knop-checkout > paired.json
```

This archives the pinned tree into two disposable directories, validates its
version and file hashes, applies the patch to the candidate arm only, runs both
original 22-case verified navigation suites and 15 additional candidate tests,
and outputs all matched fixture records with separate stable and change-control
summaries. An oracle knows the desired route in each arm. The harness checks the
actual Brain step and current index at every tick and the fixture's terminal
answer, while refusing any real model boot. This is a scripted test oracle,
not an independent real-world verifier.

## Observed result, using the same scripted oracle and exact paired inputs

| Fixture group | Correct baseline / candidate | Baseline requests | Candidate requests | Request count change |
|---|---:|---:|---:|---:|
| Stable menus (28) | 28 / 28 | 92 | 64 | -30.43% |
| Change/ineligible controls (20) | 20 / 20 | 85 | 124 | +45.88% |
| All (48) | 48 / 48 | 177 | 188 | **+6.21%** |

For seven structural taps, the stable cases use four vs two scripted requests;
for ten, five vs three. The 12 regressions are concentrated in the dynamically
changed routes: an early miss disables further prediction, whereas a baseline
shorter chain may have been exhausted and the model has an opportunity to
observe the change before proposing another chain. Stable variants are
deliberately constructed, not held-out or representative physical device tasks.
No actual model requests, user data or handset measurements were made.

The original 22-case verified suite passed on both arms, all 15 new candidate
regressions passed, and 57/57 frozen portable suites passed on the patched
candidate (necessary host executable shim for the shell fixture). The new
tests exercise current indices, malformed/oversize transport proposals,
changing/absent/duplicate anchors, inconsistent receipts and window IDs,
early content, multiple apps, visual tasks, STOP, and task reset. They do
not independently establish physical Android STOP latency or correctness.

**Decision:** keep this isolated patch off production. Negative aggregate
result means it is not an accepted optimization. Investigate shorter adaptive
horizons or a narrowly guarded post-miss recovery in a later experiment, without
discarding the baseline fail-closed behavior or allowing retries on ambiguous
effects. The results are request counts, not seconds, and certify neither
20× nor 1,000× end-to-end.

**Follow-up:** the separately layered adaptive downgrade and ambiguity guard
in `ROUTE-1000X-ADAPTIVE-CHAIN.md` corrected the request-count regression on
this fixture set (177 → 149) and exposed/corrected 24 wrong-extra-prediction
counterexamples against fixed six. The original fixed-six rejection above
remains valid; neither patch is deployed.
