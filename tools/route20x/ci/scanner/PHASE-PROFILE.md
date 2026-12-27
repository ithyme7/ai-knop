# Native scanner phase profiling (isolated CI)

The rejected proof-only scanner did not improve total time in the previous paired emulator run. Instead of assuming its CPU savings matter, this diagnostic instruments the general exact-read scanner in a disposable build. It does not change production sources or enable a new fast path.

Seven contiguous monotonic-clock phases cover window-root acquisition, setup/worker queue, root refresh, tree collection, option construction, source verification, and callback queue. The remainder is reported separately. Instrumentation overhead is included; no timing correction is assumed. The runner requires complete nonnegative accounting and all correctness controls. No failed proofs are silently excluded.

There are six newly launched and six stable-foreground proofs per scene shape (small/dense), plus one declared stable warm-up per shape. Each proof includes the unpinned first and pinned second scan. Restarting a fixture is not a cold Jarvis task; remaining in a fixture is not a warm real-world task. No model or task runs are made. The exact numerical answer is verified independently.

Separately, [run 52053096703](https://github.com/ithyme7/ai-knop/actions/runs/52053096703) passed the actual frozen 10.6 private-file handshake on an owned API 35 emulator. It observed one outbound link envelope and the native connected accessibility marker. Host launch to outbound link was 2200.096 ms; host launch to observed marker was 5112.598 ms (includes launching and host polling/observation overhead). These are not upstream model latency, a paired task result or handset measurements. The client had accessibility controls and capture disabled. See the raw classified result in the link-peer results directory.

## Measured result: 2026-12-27

[CI run 52053650637](https://github.com/ithyme7/ai-knop/actions/runs/52053650637) passed all seven safety/proof controls and all 24 measured two-scan proofs, plus two declared warm-ups. All 52 component observations are retained in `results/phase-profile-emulator.json`.

| Scene | First, newly launched | Second, newly launched | First, stable | Second, stable |
|---|---:|---:|---:|---:|
| Small | 113.181 ms | 64.350 ms | 7.248 ms | 6.982 ms |
| Dense | 87.469 ms | 10.881 ms | 5.510 ms | 5.263 ms |

Each cell is a median of six scans, not task duration. Collection, root acquisition/refresh and source refresh accounted for much of the newly-launched cost; option construction and callback scheduling were relatively small. Phase medians need not sum to the total median. All groups are small, from one hosted emulator; no causal claim about OS cache, JIT or scheduling follows. This makes a further option-construction optimization a low-priority experiment. It does not justify removing complete privacy traversal, independent verification, freshness checks, or STOP.
