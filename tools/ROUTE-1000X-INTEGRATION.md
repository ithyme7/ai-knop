# Combined default-off Termux experiment

**Status: isolated offline experiment only. Neither 20× nor 1000× is proven.**
Do not install or merge this stack into production. No real model, Android,
user data, APK install, phone automation or timing measurement was performed.

The fixed reference is Android 10.6 at
`d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3`. Apply, in order, the existing
long-chain, adaptive-chain, warm-preflight and evidence-wire patches, then
the new integration-policy patch in a disposable archive, checking SHA-256
before and after the layers. No production file is changed by this PR.

The three optional features are independent frozen constructor-only booleans:
long forecast (including one-way downgrade), exact evidence delta, and
task-free warm preflight. Unknown/non-boolean options are rejected. The default
Session creates the original two-step transport and prompt; Android payloads
or model output cannot enable any feature. A six-step proposal is valid only
when explicitly enabled **and** the current host observation offered a long
forecast. After downgrade or missing offer, reject the entire optional long
suffix, not the current separately validated action. There is no experimental
deployment flag in normal startup, no persistent route or task-data cache,
no device scope extension, and no new action permission.

## Reproduction

```sh
python tools/route20x/termux/compare_stack.py /path/to/ai-knop-checkout
```

The runner uses the repository's existing reference object, not the current
working tree, and applies all patches in temporary directories. It invokes a
separate scripted local subprocess via the real 10.6 Session, Brain,
Server.ask/structured, AndroidTurn and JSON-RPC pipe. The fake subprocess
accepts only scoped metadata, the ephemeral read-only thread, and the
Android observation/decision protocol; the fake knows the desired route in
both arms and has no inference or device access.

Ten cases: stable path, marker change, incorrect extra-horizon suggestion,
window switch, explicit context compaction during a long-goal task,
invalid completion proof, STOP during the route, uninvited long suggestion
(with attempted option injection in Android payload), two-app scope, and
uninvited long suggestion after downgrade. The fixture checks current indexes,
expected answer, rejection of false completion, no output/action after
cancel, ledger clearing, subprocess cleanup, and absence of task data
before actual submission. The independent receiver reconstructs facts and
the user goal from actual wire payloads, with deliberate context-memory reset
on compaction; this is not a measurement of a real model's recall.

All 10 baseline and all 80 experimental flag/case runs passed twice, with
identical reported digests and metrics on the two repetitions. The ten all-off
cases exactly match the original baseline's recorded JSON-RPC messages,
action/result events, pre-task methods and wire reconstruction findings.
Warm preflight never changes the task protocol in the eight-way matrix:
only initialize, initialized and model/list are allowed before submission.
The metadata readiness wait is a fixture prerequisite, not a latency test.

| Long | Evidence | Warm | Scripted requests | Observation text bytes | Exact reconstructed packets |
|---|---|---|---:|---:|---:|
| off | off | off | 57 | 113,394 | 45/57 |
| off | off | on | 57 | 113,394 | 45/57 |
| off | on | off | 57 | 107,052 | 57/57 |
| off | on | on | 57 | 107,052 | 57/57 |
| on | off | off | 55 | 113,972 | 43/55 |
| on | off | on | 55 | 113,972 | 43/55 |
| on | on | off | 55 | 107,080 | 55/55 |
| on | on | on | 55 | 107,080 | 55/55 |

Counts are per ten deliberately constructed cases, not a representative
usage sample or time saving. Relative to actual baseline, all-on reduces
fixture decision requests by 2/57 (3.51%) and serialized observation text by
6,314 bytes (5.57%). The stable path uses five to three scripted requests;
the window-change case goes the other way, from five to eleven, because a
window change invalidates the active long suffix and disables speculation
for that task. Keep that safety gate. The evidence-only combination actually
uses 28 fewer observation bytes than all-on in this particular mix.
There are twelve baseline receiver failures after simulated compaction
because the original full goal is no longer available to that scripted
receiver. The evidence flag fixes the deliberate wire-memory-reset fixture;
the underlying scripted decisions were correct in both arms. No claims of
twelve real AI failures, token savings, or end-to-end speedup follow.

Existing default-off portable check suite: 57/57 (temporary local shell
path shim for python/python3/sh/sleep). Separately, the evidence suite
passed 16/16 against the composed tree, and the warm-preflight suite 19/19
using the equivalent constructor policy instead of its standalone
`prewarm_live=True` argument. These are local results, not device attestation.
The JSON report with per-case results and digests is
`tools/route20x/termux/results/integration-local.json`.

## Next decision

Do not multiply the synthetic request ratio by JVM or preflight ratios.
The window-change regression and unknown model behavior remain limitations.
Before enabling any composed feature on real Android, independently validate
scope, window/receipt freshness, cancellation, correctness, cold/warm timing,
actual model calls and user-visible outcomes against the pinned baseline.
The Android local route runner remains separate until trusted profile and
installation provenance exist. The signed paired-device gate remains the
only milestone criterion; no evidence here can satisfy it.
