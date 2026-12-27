# Native exact-read scanner: runtime proof and proof-only component experiment

## Verified actual Android scanner component (not a Jarvis task)

[GitHub Actions native scanner run](https://github.com/ithyme7/ai-knop/actions/runs/52051121059),
job 160942154121, passed at exact commit
`9f0c275f4883856a0bafe43f698d5fa32c8ac8b5`. The first run failed to
receive the test service readiness file, after a successful compile and
APK build. Explicitly launching the disposable test package before
binding its service enabled the second run. No production service,
account, or handset was involved.

The test-only APK used the actual pinned 10.6 Java source with the prior
exact-read patch, verified source hashes, its own application ID, no
requested manifest permissions, no screenshot/gesture capability, no
model link, and no model or arbitrary-command entry. A test subclass of
the existing Controls provided the real Android accessibility window and
STOP-overlay availability checks, with only the fixed synthetic Atlas
app eligible. Its private test requests could choose only a nonce and
first/second observation. This exercised the actual LiveScreen scanner
and ExactViewportRead proof, not the LiveAgent task lifecycle or ordinary
user submission/consent path. The probe explicitly passed a synthetic
grant; it cannot establish a real user's grant.

| Native component control | Result |
|---|---|
| Clean single-node values | Correct exact answer after two scans: synthetic version 10.6.3 and count 3341 |
| Missing requested label | Abstained |
| Duplicate label | Abstained |
| Invalid numeric value | Abstained |
| Clickable requested label | Abstained |
| Synthetic private-text sentinel | Full scanner rejected with existing private-text guard |
| Changed foreground fixture app between scans | Second observation rejected |

All seven controls passed. Median first-scan duration across the seven
heterogeneous cases: **137.159206 ms** on the hosted Android API 35
emulator, measured within the test service from scan invocation to
callback. The clean pair was 354.543329 + 170.590973 ms. These include
Android accessibility IPC and scheduling, not user submission, real model
latency, display of a Jarvis result, or physical phone operation. No
paired task speed ratio can be derived from them. Native STOP
availability/window checks are not independent STOP-under-load proof.

## New proof-only scanner component

`tools/route20x/exact-scan/exact-scan.patch` layers on the prior exact-read
patch. It introduces an **uncalled** component lane, not a feature
activated in Jarvis. It retains the original full traversal and its
8192-node / 2400-ms bounds, child-fetch completeness, private/sensitive
node checks, edit masks, native source restrictions, fresh root refresh,
requested source refresh and two independent matching proofs. The caller
must separately establish the existing model/route grant, run epoch,
STOP and window ownership both before and after each observation. The
new API rejects a missing grant or non-eligible task, and the partial
proof frame cannot be serialized as an ordinary model payload.

The experiment skips parent IPC/action classification/ordinary model
option creation and package-manager search resolution in the exact-only
lane. Instead, it retains only the original requested numeric
proof and a bounded task-local SHA-256 comparison of structural and
visible node fields, length-framed UTF-16. No unrelated raw text is
stored, persisted, forwarded or logged by this added fingerprint. It
rejects oversized text, foreign nodes, web content, and visible loading
sentinels. Failed or changed proofs must trigger a new full ordinary
observation, never mix proof-only frames with ordinary frames. This
stricter coverage can cost additional time and reduces eligibility.
No production owner wiring exists yet; a future integration must prove
the real lifecycle before use.

[Host compile validation](https://github.com/ithyme7/ai-knop/actions/runs/52051719143)
passed at `4bc8dec0af8686f4d747eb75abf8782cebed33d2`: 164 compiled
Android source classes, 13 source wiring checks, 3,084 JVM stamp
assertions with identical repeat results, and 57/57 portable controls.
These do not prove a native speed improvement.

## Required comparison

The next native comparison is defined in
`tools/route20x/ci/scanner/probe.py`. It must independently pass the
seven control cases in **both** scan modes, then collect two declared
warm-up pairs and twelve measured warm pairs, alternately ordering the
general and proof-only lanes across small and denser native fixture
scenes. Both frames and all pairs must agree with the independent
fixture expectation; changed profiles or proof failures fail the test,
not disappear from a timing report. The phase times are internal
emulator component timings only. The comparison is between two
experimental scanner implementations, not original 10.6 complete task
execution. Report negative or null speed improvements honestly and
leave the candidate uncalled until native and owner verification.

The existing signed device-study gate remains unchanged. Neither 20×
nor 1000× end-to-end is established. The existing conditional 220 ms
automatic-arm/preview schedule floor and physical screen costs remain.
