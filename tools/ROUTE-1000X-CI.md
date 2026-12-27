# Hosted compile and regression validation (separate from device measurements)

The prior local execution environment became unavailable. To unblock host
compilation and actual Node CLI validation without touching the installed
phone, the experimental branch now has a restricted GitHub Actions workflow:
`.github/workflows/route-20x-host-checks.yml`. It triggers only on pushes
to `feat/route-20x` that change the experiment or workflow, has read-only
repository permissions, no third-party actions/credentials, no device
access, no artifact upload, and a 15-minute timeout. It fetches the exact
public push commit and pinned 10.6 archive, checks the SHA, then runs the
synthetic/compile-only suite. Older concurrent runs on this branch are
cancelled. Main and the installed app remain untouched.

## Verified hosted run

- Tested branch commit: `af9ed4161e793956f61bb2aa5c1dd4621a16d9c8`.
- [GitHub Actions run 3](https://github.com/ithyme7/ai-knop/actions/runs/52048739392),
  job `160934476504`, completed with **success**.
- First run identified a missing semicolon in the exact-entry patch.
  Second run compiled and tested the layered entry patch but identified an
  obsolete field reference in the draft native fixture. Both were fixed,
  and the complete third run passed. The earlier source-only checks were
  correctly not treated as compilation success.

| Actual hosted check | Outcome |
|---|---|
| Node corpus CLI | 5 seeds; 48,175 structural assertions; 12/12 mutations rejected |
| Node projection/reference renderer | 1,120 virtual scenarios; 11,367 assertions; 10/10 mutations rejected |
| Node graph floor and journal CLI | 1,089 + 3,003 checks; 5/5 + 14/14 invalid cases rejected |
| Node SHA-256 vs Python signed-plan canonicalization | All 402 binding inputs match exact digests; fixture-kind plan schema/order validated |
| Prior exact-read Android source | 162 classes compiled; 200/200 synthetic proofs; 88 fault controls; 176 parser and 1,634 fixture assertions |
| Exact-entry layered Android source | 163 classes compiled; 24 wiring checks; 256 + 128 actual JVM guard checks, identical reruns |
| Frozen portable controls on both layered patches | 57/57 passed |
| Independent fixture source/packaging | Both unsigned APKs built and aligned (API 35/build-tools 35.0.0) |

Actual runner compiled using Java 8 source/target against the Android API
35 stub jar. The compiler reported normal warnings (obsolete source/
target and deprecated APIs), not physical execution. The APKs were temporary
unsigned fixture artifacts, not installation-ready distribution artifacts.
No Android emulator, real device, actual upstream model call, verified
visual task outcome, physical timing, or speed metric was exercised.
The existing signed measurement acceptance gate is unchanged.

## Reproduce locally when authorized

With the pinned baseline object available and Node, Python, a JDK, zip,
Android API 35 and build-tools 35.0.0:

```sh
bash tools/route20x/ci/run-host-checks.sh
```

This runs only local synthetic tests/compile and temporary APK packaging
and deletes temporary files on exit. Both experimental routes remain
constructor-default off and no production app source is modified.
The fixture app renderer still needs independent actual Android tests:
native view identity, rendering and journals, lifecycle behavior and
scope isolation must be established before collecting physical study data.
The 20× and 1000× milestones remain **unproven**.

No real handset setup was authorized by this run. The next stages are
isolated Android runtime smoke testing where available, then a separately
authorized controlled physical test with independent timings and review.
A hosted compiler success is not a substitute for either stage.

## Native fixture runtime smoke — verified

[GitHub Actions emulator run](https://github.com/ithyme7/ai-knop/actions/runs/52049711101)
(job 160937609044, exact commit `c22ad6a082b0bfb2dcf9816ef4b7c1b1250dd2d2`)
completed successfully. The two initial attempts failed before Android
started: the runner lacked the emulator binary, then lacked access to
the KVM device. The final workflow obtained the official Android SDK
packages using runner licenses and granted an ACL only to the UID of the
disposable GitHub-hosted runner, removing it on cleanup. It did not use
a user handset, real account, production APK or upstream model.

Two temporarily signed synthetic fixture APKs were installed only in a
new, guarded API 35 x86_64 emulator. A host operator followed ten known
test witnesses and checked actual Android accessibility nodes. Eight
positive controls were internally consistent; both deliberate synthetic
forbidden-action controls were detected. The fixture journals recorded
163 actual events including reorder, delayed transition, replacement and
cross-app activity. This is native fixture evidence, not visual/pixel
verification, a Jarvis task, independent STOP measurement or a speed
comparison. No actual model call or physical device run occurred.

The [host run on the same commit](https://github.com/ithyme7/ai-knop/actions/runs/52049711123)
also passed the full compile and portable regression checks (57/57).
The renderer also deliberately allows the negative continuation; it
does not simulate a successful agent STOP by disabling it.

The next isolated check should exercise the actual patched Java scanner
against these fixture apps without enabling action or model access; even
that will not prove full submission-to-result task performance.
