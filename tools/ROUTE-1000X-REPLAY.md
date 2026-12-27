# Bounded variant bitmask and full local replay benchmark

The indexed route lookup is already only tens of nanoseconds in the warmed JVM benchmark. The prior Java kernel still allocated a fresh temporary list every time it matched the remaining route variants, including checks before and after each accepted step. This change replaces those per-check lists with a bounded 4-bit live-variant mask over the immutable indexed route list. All scope, revision, receipt, marker, final scan, expiry and STOP checks remain. Variants are removed only by expiry or independently observed shapes, and they cannot re-enter an active task. Multiple live variants must still agree on **both** action and landmark before a permit is issued.

Identical whole witnessed suffixes now retain the newest independently proved representative rather than the oldest insertion. If an older duplicate expires while a newer identical proof is still valid, this avoids a needless fallback. No new shape, action or merged route is synthesized. If a distinct route expires after actual variant selection, another incompatible route cannot be resurrected.

## Matched local benchmark

Compare the exact pre-change Java kernel from published commit `2dd6181e18dcfd62d0b387e0ed2c2406cb9a580d`, file SHA-256 `e458d983f4d538c927ea7cb1937cf368f0ce8b3d6468da4eeff5825ce9324bbd`. This is the immediately preceding experimental kernel, **not Android 10.6 end-to-end**.

```sh
git show 2dd6181e18dcfd62d0b387e0ed2c2406cb9a580d:tools/route20x/java/RouteKernel.java > /tmp/RouteKernel-control.java
sh tools/route20x/java/compare_replay.sh /tmp/RouteKernel-control.java
```

The script verifies the control source hash, relocates only its package name into a temporary directory, compiles both implementations and the same benchmark harness into one JVM. Each timed task opens a warm owner task, prepares a one-use permit, accepts the reordered synthetic final frame and verifies a receipt, repeats for three actions, and hands terminal evidence to the verifier. All three expected actions and marker indices are checked. Setup/training, synthetic frame creation and independent evidence fixture creation are outside the timing. At 16/64 witnesses the four whole variants share a first action and diverge on the actual observed second shape. Both arms use the same prebuilt immutable frame sequence, 5 warmed trials and 7 alternating 40,000-task trials; report median ns per complete local replay, not per lookup. Current-thread allocated bytes from the JVM's ThreadMXBean, when supported, are measured outside each timed interval and reported separately. No Android scans, UI previews, app launch, transport latency, model calls, or independently witnessed result rendering occur in this benchmark.

| Witnesses | Old 3-step replay | Mask replay | Local speedup | Allocated bytes/replay |
|---|---:|---:|---:|---:|
| 1 | 477.6 ns | 280.3 ns | 1.70× | 1520 → 272 |
| 16 | 545.2 ns | 280.2 ns | 1.95× | 1544 → 296 |
| 64 | 567.8 ns | 289.1 ns | 1.96× | 1544 → 296 |

Repeat using the same final harness: 1 witness 547.3 → 248.8 ns (2.20×); 16 607.5 → 323.3 ns (1.88×); 64 657.1 → 342.1 ns (1.92×). Identical allocation figures. At 64 witnesses current-thread allocation fell ~80.8% in both runs. JVM scheduling/JIT may vary. These ratios cannot be multiplied by the earlier lookup ratio to claim a whole task speedup.

## Regression validation

- 24 Java kernel tests (three additional expiry/pruning checks), 14 structural-row checks, 53 bridge fixture assertions, 8 source wiring/mutation tests passed.
- The patched but disabled Android 10.6 runner still compiles against the same Android API 35 stub jar (188 classes). No APK, no installed-phone changes, no runtime scope provider or physical STOP evidence.
- 48 Python route20x tests (including the new independent measurement protocol) passed. This tranche still requires actual paired independent Android observations before any 20× or 1000× completion claim.
