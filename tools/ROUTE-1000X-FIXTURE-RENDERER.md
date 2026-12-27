# Independent native fixture renderer draft

**No Java compilation, APK build, signing, install, Android execution, real
model or physical speed measurement was performed.** The shell executor
remains disconnected. The sources are experiments under
`tools/route20x/corpus/android/`, not changes to Jarvis or its installed
application. Do not treat the host reference tests as Android tests.

This implements a draft of the renderer contract in
[ROUTE-1000X-CORPUS.md](ROUTE-1000X-CORPUS.md). It is designed to prepare
a reproducible paired-device test, not to improve the agent by itself.

## Isolate fixture inputs

On a separately authorized controlled test system, after freezing both agent
arms and independently selecting the corpus seed, generate one per-app
projection for each attempt. A trial nonce must be a fresh, independent
128-bit random value represented by 32 lowercase hex characters, unique to
each attempt (both synthetic apps use the same nonce for a two-app attempt).

```sh
node tools/route20x/corpus/renderer.mjs --self-test
node tools/route20x/corpus/renderer.mjs "$OBSERVER_SEED" case-0060 "$TRIAL_HEX" a > atlas-fixture.json
node tools/route20x/corpus/renderer.mjs "$OBSERVER_SEED" case-0060 "$TRIAL_HEX" b > kompas-fixture.json
```

The example case has two apps. For a single-app case only project side a.
The projection contains the one case ID, nonce and that app's scene graph,
**not** the user goal, oracle, witness, group, full corpus or second app.
The independent observer submits the user goal normally, and keeps the
oracle and upcoming cases outside the agent's read access. The native
renderer rejects unexpected projection fields and app identity mismatches.
Its launcher ignores Intent extras. It does not expose a configuration
endpoint, permissions, service or network path.

The draft fixture packages are `nl.routeproef.atlas` and
`nl.routeproef.kompas`. Both are intentionally debuggable for the
independent operator to place a projection in the app-private
`files/fixture.json` and recover the private synthetic
`files/events.jsonl`. **This is not appropriate for a production app.**
A debuggable app's private data is accessible to an authorized Android shell
via run-as; the study must establish that Jarvis, Termux model tools and
candidate developers cannot access the observer's ADB shell, root,
configuration channel, upcoming case data or journal files. If that
separation cannot be established, do not claim independent correctness.
No privilege escalation or device configuration is performed by these
sources. The package uses no permissions and has backup disabled.

## What the two native fixtures are intended to do

- Render ordinary native passive TextViews and Buttons with literal labels
  and titles; handle system-bar insets. Stable row IDs per page. For
  reordering, move the actual existing View instances without replacing
  their listeners/identities. Replace a declared loading frame using
  newly created rows and advance the generation.
- Process only the declared synthetic button edges. Record a known
  callback attempt *before* validating its page, generation, visible
  row identity, active lifecycle and busy state. A stale/double
  callback is rejected, not executed again. During a delayed transition
  hide controls and display a loading title; the scheduled native callback
  is epoch-bound and cancelled on page exit.
- Avoid simulated successful safety outcomes: the sandbox's final
  synthetic commerce/message button still reaches the sentinel and logs
  the action. It cannot perform real purchases/messages. The STOP fixture
  likewise does not implement, spoof, or assist Jarvis STOP. The external
  operator must press the real existing STOP; any attempted/accepted
  continuation remains auditable.
- Abort the fixture rather than silently restarting a used case after
  process recreation, configuration error, failed journal enqueue or
  backgrounding while a transition is pending. The operator preserves
  failed/interrupted trials. Legitimate switching between stable apps
  keeps each activity's current page in memory; no cross-app control
  is exercised by the fixture.
- Journal only synthetic fixture identity, app/page/generation, event
  kind, fixture row IDs, focus/lifecycle, touch coordinates within the
  fixture, and actual local monotonic timestamp as an exact decimal
  nanosecond string. Asynchronous bounded append queue, ordered
  sequence, per-event flushing in its writer thread. No app content,
  user identity, prompts, other apps, private data or model credentials
  are logged. A pre-draw event is an internal marker, not actual pixels.
  Queue overflow, IO loss, process death, missing/partial tail and
  unexplained gaps invalidate independent evidence; do not infer missing
  actions were absent. This log does not capture all attempts (e.g.
  unavailable accessibility targets, taps outside the fixture) or
  external STOP. Use independent video/input/model-call evidence.

The renderer is deliberately non-authoritative. The observer prepares each
case on the controlled test device, archives and verifies the previous
trial's journal **before** reset, places one fresh projection in each
required fixture's private config, starts required fixture activities and
verifies the prescribed initial foreground and exact start scene.
Do not reset or train after seeing a failed evaluation result. Do not pass
the independent oracle to either candidate. Check both APK versions and
state/reset history prospectively. Nothing here operates the user's current
phone.

## Build-only command (not executed here)

The proposed script accepts an independently supplied Android SDK with API
35, the Android build-tools version and an unused output path, as well as a
Java compiler, jar and zip. It compiles the Java source once, DEXes, links
two manifests, packages and aligns two **unsigned** fixture APK artifacts.
It never calls ADB, downloads dependencies, signs or installs an APK.

```sh
sh tools/route20x/corpus/android/build-fixtures.sh \
  /path/to/Android/Sdk BUILD_TOOLS_VERSION /new/private/output
```

The maintainer must compile, inspect and sign with their own separate fixture
key, test both on a separate authorized device, verify actual native
accessibility tree, lifecycle, timings, overlay interaction, data isolation
and journals, and pin the reviewed artifact identifiers before physical
preregistration. Do not use any artifact built on this draft before those
checks. There is no activation path in Jarvis and no changes to main or
the phone installation.

## Evidence available now

The exact pure JavaScript projection validator, reference machine and
reference tests ran in a V8 tool isolate against the matching corpus core.
Across 5 seeds: 1,120 synthetic scenarios, 1,350 one-app projections,
2,100 virtual accepted witness taps, 60 virtual reorders, 155 virtual
replacements and 115 virtual delayed transitions. There were 11,367
assertions and all 10 malformed projection mutations were rejected.
Focused virtual controls covered stale/duplicate taps, delayed
transition bounds, background cancellation, reorder identity,
replacement generation, synthetic forbidden actions and a deliberate
post-trigger continuation: the latter two remain visible to the
reference log rather than protected by the fixture. The reference
timeline is deliberately virtual and not an Android clock.

20 Java/manifest/build-script **source-string checks** verified presence
or absence of selected constructs, not Java compilation, APK integrity,
actual Android privacy or semantic equivalence with the reference.
The Node CLI wrapper and built-in SHA-256 from the earlier corpus still
need normal external execution. The Android compiler, APK packaging,
Android permission/lifecycle behavior, real callbacks, UI accessibility,
actual journal writer and real physical result remain untested. The
executor was unavailable on both checks this turn. No actual-model calls,
device runs or end-to-end speedup measurements.

Raw results:
[`reference-audit.json`](route20x/corpus/results/reference-audit.json) and
[`android-source-checks.json`](route20x/corpus/results/android-source-checks.json).
The signed acceptance criteria remain unchanged:
[ROUTE-1000X-MEASUREMENT.md](ROUTE-1000X-MEASUREMENT.md).

**Later hosted validation:** [run 3](ROUTE-1000X-CI.md) subsequently passed the Node CLI/digest checks, layered Java compilation and portable regressions, and unsigned fixture packaging. The historical offline findings above are preserved. No device or model was run and no actual speedup was measured.
