# Task-free Live preflight: overlap the first bootstrap metadata round

The reference is the exact Android/Termux 10.6 source commit
`d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3`. This is a separate
experiment against that reference; it is **not combined** with the
long/adaptive route patches or the Java route runner. No production source
is changed by the branch. Even the disposable patched Session requires
explicit `prewarm_live=True`; the normal constructor and launcher leave
the new preflight disabled.

## What is overlapped

The existing warm slot launches an isolated task-free Codex process and
sends only initialize. After the first actual user task observation,
`Server.boot` consumes the reply, sends initialized, requests model/list
and then starts an ephemeral read-only thread. Model availability cannot
be guessed or cached across user accounts or tasks.

The candidate uses the already-existing Android Live phase 5 preparation
signal, when the user has initiated Live but the first model decision may
still be waiting for app opening or screen scanning. It does **not** prefetch
model availability merely on text typing hints. The idle owner completes
the existing initialize handshake and sends the same model/list request
only after successful initialize, retaining only the IDs with image support
on this same spare process. No thread/start, turn/start, dynamic tool,
task goal, screen, receipt, image, account selection, or prior conversation
data is sent during preparation. Model/list may still require an external
provider metadata round; do not activate the experimental behavior without
validating the actual provider and device behavior.

- The existing event-driven slot wait can also observe the spare CLI stdout
  while the preflight is pending, with a bounded 1.5 s preparation-read
  window. The idle owner performs a bounded nonblocking read and at most
  16 frame parses per wake. A small atomic nonblocking write sends the
  initialized notification and model/list request in the same order as
  normal boot. No extra reader, worker, spin loop or independent action
  owner is introduced. After the window, pending data remains for adoption;
  after ready, the additional pipe watch is removed.
- On actual submission the normal owner adopts the process, its RPC
  counter, any partial frame and the model-list state atomically as a
  single-use handoff. If initialize or model/list is pending, it completes
  that exact response; if ready, it uses the metadata. It does not duplicate
  either request. A normal valid model/list error or missing image support
  still selects the default as in 10.6. A malformed record or attempted
  permission request fails closed. The actual thread must still be
  ephemeral/read-only as checked by the existing code.
- Phase exit, STOP, bye, expiry and process death revoke preparation. A
  text request cannot adopt a Live-only preflight. The ordinary typing
  hint's initialize-only behavior is unchanged. An active task owner
  stops speculative idle reading; pending metadata may be adopted only by
  the normal Live owner. No evidence, permission or user data survives
  disposal. A valid metadata result is from the same short-lived process,
  not a persistent model availability cache. If provider availability
  changes in the interval, the actual thread start may still differ or fail.
- A failed task-free warm process can be discarded before the ordinary
  cold bootstrap on a real request. No real model turn or action is
  replayed. An invalid scope, permission prompt or malformed reply on the
  real owner path still aborts. Existing Android STOP and user-control
  mechanisms are unchanged; physical STOP latency is **not** established.

## Reproduce

```sh
python3 tools/route20x/termux/compare_warm_preflight.py /path/to/ai-knop-checkout --repeats 5 > paired.json
```

The runner validates the pinned manifest and both source file SHA-256
hashes, archives the frozen tree into two disposable copies, applies the
patch only to the candidate, runs the original preparation suite on both
arms and 19 additional candidate tests. It alternates arm order and lead
order while executing the real 10.6 Python Session/Server over local stdio
with a **fake** child, never a real Codex process. The fake child accepts
only initialize, initialized, model/list, thread/start and rejects every
possible task-carrying method. It injects split frames with 40 ms
initialize, 100 ms model-list and 25 ms thread-start artificial delays
in both arms. The clock measures actual local submit-to-fake-thread-ready
wall time, not first-token, model execution or Android task completion.
The 250 ms lead is simulated app-opening/scan time available for overlap;
it is present in both arms. Cold samples have no preparation at all.

## Observed local results (five pairs per lead per run)

| Prep lead | Run 1 median baseline → candidate | Run 2 median baseline → candidate | Median paired saved, runs 1 / 2 |
|---|---:|---:|---:|
| Cold/no prep | 193.97 → 191.01 ms | 199.48 → 193.29 ms | -1.74 / -1.29 ms |
| 0 ms | 186.58 → 192.29 ms | 188.69 → 188.22 ms | -4.67 / +0.54 ms |
| 25 ms | 169.40 → 175.27 ms | 167.22 → 166.66 ms | -1.58 / +1.82 ms |
| 75 ms | 126.88 → 111.79 ms | 127.68 → 131.35 ms | +15.32 / +10.23 ms |
| 150 ms | 127.13 → 37.09 ms | 127.35 → 41.36 ms | +90.23 / +85.73 ms |
| 250 ms | 132.23 → 26.80 ms | 127.63 → 26.27 ms | +103.45 / +101.21 ms |

The 150 and 250 ms leads improve every pair in both runs. At 250 ms, the
post-preparation bootstrap ratio of medians is 4.93× and 4.86×,
respectively. This is a local demonstration of overlapping an **injected**
100 ms metadata delay, not a measured improvement of any real network or
LLM. With the common 250 ms prep interval included, even this toy
bootstrap is about 1.38× / 1.37×, not five times the whole task. Cold and
very short lead results are mixed or negative; there is no reliable cold
speedup. Lead duration on representative Android workloads and actual
model/list latency are unknown. This affects the initial bootstrap only;
it does not accelerate a warmed existing model round.

The raw 60 paired local sample records and summaries are retained in
`tools/route20x/termux/results/warm-preflight-local.json`. Both runs
preserve the intended model selection in these normal mock cases and use
one initialize, one model/list and one thread/start per Live sample.

19 additional tests passed: partial initialize/list adoption, ready
adoption, no duplicate RPCs, model availability/default fallbacks,
permission/malformed data before and during adoption, ordinary thread
guard, STOP in each state, expiry/phase exit, text race and text hint,
single-process scope, bounded watch window, real idle wait and its fallback.
The original warm preparation suite passed unchanged on both arms.
The complete final patched portable suite also passed 57/57 checks with
a host executable shim for the shell fixture.

**Decision:** retain default-off. A realistic task test needs to quantify
the preparation lead, actual metadata round, CPU/energy, model identity,
privacy and physical STOP with the independent measurement protocol. No
actual model calls or device runs were made, no installed phone or main
changes were made, and this result proves neither 20× nor 1,000×
end-to-end. A 100 ms real saving, even if independently confirmed, would
be about 0.4% on a hypothetical 25 s full task.
