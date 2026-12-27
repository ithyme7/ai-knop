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
