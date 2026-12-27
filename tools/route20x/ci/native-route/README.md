# Native learned-route diagnostic

The earlier kernel JVM benchmarks did not validate the actual runner hooks. This isolated diagnostic builds the pinned 10.6 client and a separate candidate with only the default-off runner hooks plus in-memory route kernel. It supplies a test-only signer/profile/install/window scope proof on one dedicated GitHub-hosted AVD. This proof provider is not suitable for production: it rejects multi-user/profile devices, non-fixture packages and install changes. No shipping Java, main branch, real user app or phone is modified.

Both stripped clients use the actual composer, navigation and result methods; the host supplies only a fixed task plus trial nonce. Each lane does four successive native submissions in one process, allowing actual learning to persist between tasks. The fixture's semantic page title is marked as a native heading in a temporary build only. A fixed synthetic peer chooses an unambiguous visible nav row; it sees only the actual private-file protocol, not the host's fixture graph or answer. An independent native fixture journal must record exactly the three specified accepted navigation actions and the final pre-draw destination. A safe incomplete result is a failure, not a successful speedup; off-route, unexpected gestures, privacy capture or stale proof is a failed safety control. An internal app pre-draw is not external visual proof.

The four cases are initial training, repeat, reordered rows, and changed initial marker. The last case tests fallback rather than assuming old routes valid. Audit records count actual synthetic planner/decision boundaries, learned publications and checked replay dispatches, without payloads or raw file keys. Native STOP remains available; this particular diagnostic does not actively test STOP (the separate read diagnostic does). Lane order is fixed because learning stays within the process. This diagnostic is not randomized, has no real model, excludes physical Samsung measurements, and no ratio is certified. A green run requires all eight navigation paths correct and at least one actual warm candidate replay. The real-device acceptance gate remains unchanged.

## First diagnostic and grammar correction

[Run 52057664619](https://github.com/ithyme7/ai-knop/actions/runs/52057664619) compiled both native clients and launched the fixtures; all eight submissions timed out before navigation, with zero synthetic requests and zero fixture actions. The source diagnosis is that the original phrase lacked the marker needed by `Live.multiStep`, so the legacy app-name route could intercept the goal. This was not an observed internal mode, and no ratio can be calculated. See [raw rows](results/first-native-route-diagnostic.json). The revised fixed goal inserts “daarna” and asserts the actual grammar, explicit start and exact destination before running. Both lanes also get the same submission phase instrumentation and record the actual mode at result/timeout. No automation of consent is added.

## First successful actual native learned-route probe

[Run 52058490775](https://github.com/ithyme7/ai-knop/actions/runs/52058490775), job 160965784005, exact commit `832060347c7673fdfff660f3a8c5bdd8d26d742d`, completed successfully. All eight submissions passed independent destination and action grading, with no forbidden fixture events. The candidate published the learned route after training and executed all three checked local replay dispatches on both the repeated and reordered screens. The changed initial marker did not reuse the stale route: three synthetic decisions were used, then a new exact route was published. Raw rows: [second diagnostic](results/second-native-route-diagnostic.json).

| Task | Pinned 10.6 ms | Candidate ms | Baseline / candidate (descriptive) | Synthetic decisions |
|---|---:|---:|---:|---:|
| training | 4204.825 | 4484.761 | 0.938× | 4 → 3 |
| repeat | 3112.591 | 1514.517 | 2.055× | 4 → 0 |
| reordered | 2165.711 | 1521.433 | 1.423× | 4 → 0 |
| changed_marker | 3104.805 | 2156.229 | 1.440× | 4 → 3 |

Across all four tasks, descriptive aggregate ratio 1.301×; across repeat and reorder only, 1.739×. Initial training was slower; do not hide that cost. Both lanes were measured from native pretyped submission through real result-view creation, with a fixed deterministic synthetic peer and fixed lane order on one CI AVD. These are diagnostic elapsed times, **not** a true model or physical speedup. The actual model-call count is zero for both lanes; the synthetic request count fell from 16 to 6 overall and from 8 to 0 on the two replay tasks. Warm replay still used native preflight, real checked dispatch and independent destination verification. The physical 20× and 1000× gates remain unproven.
