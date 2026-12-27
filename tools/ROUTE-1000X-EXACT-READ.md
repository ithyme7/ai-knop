# Exact current-viewport numeric reads (isolated Android experiment)

**This does not demonstrate a 20× or 1000× end-to-end speedup.** No Android
device, real model, physical task timing, release or installed application
was exercised. This default-off patch is a separate experiment against pinned
10.6 commit `d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3`, not a patch
to the production application or a combination with the arrival/perception
experiments.

## Candidate

Avoid one planner boundary entirely when the user explicitly requests literal,
unambiguous numeric data from the *current* approved native screen:

- `Lees op dit scherm de waarde bij ‘Versie’.`
- `Lees op dit scherm de waarden bij ‘Versie’ en ‘Aantal’.`
- `Lees op dit scherm de waarden bij ‘Duur’, ‘FPS’ en ‘Opslag’.`

The grammar allows one to six explicitly quoted, distinct known measurement
labels. No arbitrary goals, app switches, text entry, calculations, historical
context, account fields, currency, secrets, or free-form interpretation.
Only a visible, fully contained, enabled, passive native leaf with a single
literal `Label: numeric value` is eligible. A name/value split, description-only
value, missing label, recognized duplicate (including malformed/overlong
duplicates), conflict, unsupported format, or uncertain frame disqualifies the
entire local answer. Respect existing goal/share/secret policies. Any unsupported
goal uses the ordinary agent.

The experiment only arms after the approved current start window, with the
existing direct-navigation permission and STOP control. Only the single
ordinary approved app may be read. Watch, calm, prior context, dedicated
page reading, explicit spoken results, previous model rounds and actions are
excluded. The ordinary constructor still selects false; no app text, UI
setting, or model output can enable the experiment.

Collect on the existing worker with the entire privacy traversal. Refresh the
root and each requested proof node, preserving exact value and rectangle.
Reject web, loading, editable/masked, foreign or incomplete screens. Node
verification uses a supplementary 200 ms budget per scan, with checks around
refresh; this is *not* a hard Android IPC deadline. A second independent
complete scan must confirm all requested values, source node identities,
geometry, screen key, window, package, movement and absence of observed
content/window events. Revalidate run/epoch, STOP, scope and foreground
immediately before finishing. If an observation became stale, re-observe
normally; if proof is incomplete or ambiguous, do not claim local success.
No extra actions, image capture, network message, persisted proof data or
background permission is introduced by this branch. Normal fallback can
still use the existing user-approved sharing/model path.

The result explicitly says what Android reports, not what OCR or an independent
human has verified. Existing result UI and user-initiated follow-up remain
available.

## Reproducible evidence

```sh
python tools/route20x/exact-read/compare_exact_read.py /path/to/10.6/git/checkout \
  --android-jar /path/to/android-35/android.jar
```

The runner archives the exact pinned source, checks file hashes, applies the
patch in a temporary directory, compiles all application sources against an
Android API stub jar, and runs two deterministic JVM fixtures twice.
The only temporary compile accommodation is qualifying the baseline
`android.text.InputFilter` wildcard ambiguity in two unrelated source files.

- 162 Android source classes compiled (compile-only, no APK).
- 7 positive command forms satisfy the actual frozen goal and scope checks;
  frozen local fast/search/reflex/scroll/read/draft classifiers reject those
  exact commands (not a complete model execution).
- 33 rejected command forms, 10 preserved literal-value cases, 176 parser/
  proof assertions; 28 source wiring checks.
- 200 same-input positive synthetic cases, 200 correct candidate local
  proofs. Scripted planner-boundary counter: 200 baseline, 0 candidate.
  This counter is **not a real inference call count**; the harness invokes
  the extracted methods using explicit fake node/window/scan transport.
- 88 synthetic negative/fault cases, including value/node/geometry changes,
  unsupported content, duplicate labels, foreign nodes, stale windows, late
  event, scope changes, interruption, STOP and pause. All rejected or fell
  back as expected. 1,634 fixture assertions. Both fixture reruns identical.
- 57/57 frozen portable regression controls passed against the patched
  disposable checkout (temporary interpreter-path shim; no source changes).

Raw deterministic fixture evidence:
[`exact-read-local.json`](route20x/exact-read/results/exact-read-local.json).

## Performance boundary and limitations

Only one narrow *post-approval* planner boundary is modeled. The real 10.6
submission path may already perform app selection or model work beforehand;
`ModelLink.live()` remains required by the existing agent. Two full scans
and proof-node refreshes have costs and can make fallback slower. A live
node identifier can be reused by an app or expose misleading text; a pair of
consistent Accessibility observations is not proof of actual pixels or
semantic truth. Events can be delayed or omitted, and the final check cannot
eliminate the inherent Android UI race. Existing run/foreground/privacy
checks are preserved, not certified on a real device by this fixture.
Exact matching intentionally refuses many ordinary layouts and phrasings.

Do not extrapolate 200 repeated synthetic reads to a representative workload
or divide by zero scripted boundaries to derive a speedup. No measured
latency, cold/warm improvement, real model-round reduction, or independently
verified task success is available. The next valid comparison requires paired
real-device measurements of pinned baseline and isolated candidate, with
literal answer or user-visible task outcome checked by an independent oracle,
including rejected/fallback tasks and complete submission-to-result time.
Use the separate preregistered measurement gate; no exemption for fast paths.
