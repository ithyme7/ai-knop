# Full unsigned study build (isolated; no installation)

The previous emulator runs exercised temporary stripped clients with a deterministic file-protocol peer and test probes. They cannot establish a full physical 10.6 comparison. This recipe builds two **complete** APKs from pinned Git objects and the same developer SDK:

- Baseline: original 10.6 at `d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3`, original manifest, full Java/resources, original ModelLink and Controls, no instrumentation.
- Candidate: same pinned source plus exact-read/entry/retry/semantic-pair, combined verified route transfer, deferred reservation, natural local-only question and combined language gate. The approved mixed diagnostics for those layers are in [ROUTE-1000X-MIXED-NATIVE.md](ROUTE-1000X-MIXED-NATIVE.md) and [ROUTE-1000X-NATURAL-READ.md](ROUTE-1000X-NATURAL-READ.md). Does **not** include rejected root-handoff/catalogue optimizations or pending burst recovery.
- Candidate uses the ordinary full Controls/ModelLink; the one constructor selection and exact-read admission checks in a disposable copy bind the experiments only to the same-signed synthetic Atlas/Kompas packages, analogous to but separate from the emulator's FixtureScope.
- The study scope uses local package manager, current user/profile, same signer, unique fixture UID, immutable install stamp and fresh actual root for checked route dispatch. No profile/account or content data is transmitted or stored persistently. Each observed changed/unknown bound install invalidates that fixture's in-memory key until process restart. Visible-profile APIs are **not** proof of all users; an independent maintainer must separately verify one dedicated Android user and app installation identity. Not a general Android profile resolver or approved production feature.
- Same frozen baseline Termux source export for both arms. No fake peer, test-only service, altered manifest, task probe, extra permission or synthetic model response in these APKs.

## Build locally without device access

On an independent maintainer's machine with the exact branch commit checked out, pinned 10.6 Git object present, Python 3.12+, JDK, and already-installed Android API 35/build-tools 35.0.0:

```sh
python3 tools/route20x/study-build/build.py . \
  --candidate-commit "$(git rev-parse HEAD)" \
  --sdk "$ANDROID_SDK_ROOT" \
  --output /path/to/new-empty-study-artifacts
```

The output path must not already exist. The recipe reads the exact candidate Git blobs, applies the patches to disposable pinned copies, compiles all Java sources and packages complete resources with the stock build's aapt/d8/zipalign sequence. It checks full package/version and permissions, original model transport, absence of the native test probes, and pure fixture install identity controls. Outputs are **unsigned**, not installable production releases: baseline/candidate, two full corpus fixture APKs, identical frozen Termux source archive and a provenance JSON including actual hashes of unsigned artifacts, source inputs, recipe and SDK artifacts. The CI runner has no device/model connection; its temporary outputs are deleted and not uploaded. Build reproducibility at identical byte level is not asserted (packaging timestamps may differ).

## Before any physical study

Separate authorization and an independently operated dedicated test device are required. Do not use the user's existing phone or sign with its production key. External maintainer must review this fixture-only scope, confirm all device users/profiles, sign both study APKs and synthetic fixtures with the same **disposable study certificate**, bind the actual signed bytes and real installed Termux/config/model identity to the independently signed plan. Unsigned hashes are not the hashes of installed signed APKs; the output is **not** an attestation. Do not install either APK from this branch on the user's existing phone; the original application ID and version are preserved for an equal baseline comparison, not a side-by-side installation.

Use the actual user composer and normal full agent/link (no instrumented test result API), separate cold/warm resets, external submission/result clock, actual upstream model-call audit, all task failures and independent scope/privacy/STOP/control checks. Freeze the exact candidate, then generate the independent evaluation corpus with the observer's seed as in [ROUTE-1000X-CORPUS.md](ROUTE-1000X-CORPUS.md). Score signed paired measurements only with [ROUTE-1000X-MEASUREMENT.md](ROUTE-1000X-MEASUREMENT.md). Fixture-only acceleration cannot establish arbitrary third-party-app performance; additionally verify representativeness and general scope before claiming a broad improvement. Actual physical runs, real model calls and end-to-end speedup remain unmeasured.

## First complete build succeeded
[52078964330](https://github.com/ithyme7/ai-knop/actions/runs/52078964330), exact candidate recipe commit `f1941bb90e05594f2a5f3cc8e960d0c6b9c6330e`, completed successfully. Full unmodified pinned baseline compiled 156 classes, 88 source/resource inputs, unsigned APK 320,327 bytes; candidate 201 classes, 97 inputs, unsigned APK 348,136 bytes. Original model transport and manifest unchanged; permissions identical (five original app permissions). 401 pure install-identity controls passed. Both full synthetic fixture APKs and frozen baseline Termux source archive built. [Recorded build summary and actual unsigned digests](route20x/results/full-unsigned-study-first.json). No unsigned artifacts uploaded; CI deleted its build outputs. No signing, package install, physical device, real model call or speed measurement. Study-only scope logic has compiled and passed pure identity tests, **not** been verified by actual Android runtime observations; physical evaluation still requires that validation and independent operator authorization.
