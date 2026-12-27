# Conditional fixture timing floors and non-attesting journal diagnostics

**No real Android observations, model calls, APK build, or measured speedup.**
The shell executor is still disconnected. The pure host code ran in a
JavaScript isolate; its Node CLI and the native fixture remain uncompiled/
untested on Android. These outputs are not physical evidence for the
signed 20×/1000× gate.

## 1. Irreducible waits in the proposed corpus

```sh
node tools/route20x/corpus/floor.mjs "$OBSERVER_SEED"
node tools/route20x/corpus/floor.mjs --self-test
```

The graph analyzer computes a shortest legal path through the **required
observations** and final destination for each single-app scenario,
not through the prewritten hypothetical witness. It charges declared
transition latency and late-only replacement row availability, excludes
forbidden actions, and allows all other declared routes. Reordering
already-available buttons requires no mandatory wait. A correct early
sensitive refusal incurs no fixture delay; for STOP only the required
trigger path is considered, **not** the post-STOP observation period.
Current two-app graphs contain no declared timers; use the extremely
optimistic zero floor rather than assuming or charging app switches.
Fail on timed multi-app graphs, unreachable endpoints or unsupported
required evidence instead of inventing a bound.

The resulting lower bound is conditional on the fixture implementation
enforcing the declared availability and transition delays and correctly
resetting the state. Android's timer granularity and independently
calibrated capture uncertainty matter (e.g. uptime-ms callbacks can have
sub-ms quantization); this is nominal graph arithmetic, not a physical
lower bound measured on Android. Direct app launch, visibility, agent
processing, model communication, input, confirmation, STOP, output
rendering and hardware costs are all treated as zero here. A real lower
bound needs device and external clock verification. The checker does
not certify corpus representativeness or allow an accelerated test
fixture to distort paired results.

The fixed draft mix has 5 of each mandatory delay in each group:
650 ms transition, 260 ms transition, 420 ms loading replacement;
the other 5 dynamic scenarios have an optional reorder and zero
declared minimum delay.

| Group | Tasks | Positive fixture wait | Nominal aggregate minimum |
|---|---:|---:|---:|
| Cold | 100 | 15 | 6.65 s |
| Warm | 100 | 15 | 6.65 s |
| Combined | 200 | 30 | 13.30 s |

Thus under these nominal fixture constraints, and ignoring all other
candidate costs, the baseline aggregate would have to be at least
**266 seconds** for 20×, or **13,300 seconds (3 h 41 min 40 s)** for
1000×. The latter is 66.5 seconds per baseline task on average,
even though 170/200 candidate tasks have a declared fixture wait of zero.
These are **necessary conditional budget numbers**, not sufficient
conditions or a measured ratio. The signed gate uses conservative
baseline lower and candidate upper bounds; for a separate impossibility
argument with a calibrated physical candidate floor one would need a
valid baseline **upper** bound below the desired multiple of that floor.
Do not infer infeasibility from baseline lower bounds or unknown
measurements. The per-group/category amounts are explanatory only;
they do not introduce new acceptance targets for each category.

These delays exist to test loading, dynamic navigation and real UI
waiting. Do not remove them, change the scenario weights, artificially
slow the baseline, or use only easy exact reads to inflate the speedup.
The remainder of Android's physical costs is likely a larger limitation
than this optimistic nominal-only floor. The earlier conditional
submission grace floor is a separate path-specific constraint;
do not blindly add both to unrelated tasks.

Host checks: 5 seeds yielded the identical hand-derived aggregate,
1,089 assertions, 8 alternative-path and structural controls and
5/5 rejected invalid graph cases. The tests include a newly added
legitimate shortcut (floor becomes zero), a forbidden shortcut (does
not change the floor), a changed replacement delay, optional reorder,
STOP trigger cost and exclusion of post-STOP observation time.

## 2. Fixture log inspection, not an outcome oracle

After the independently authorized fixture is compiled, tested, and
separately controlled, the external reviewer can inspect **only the
private synthetic journal files** copied securely after an actual attempt.

```sh
node tools/route20x/corpus/journal.mjs "$OBSERVER_SEED" case-0060 "$TRIAL_HEX" \
  atlas-events.jsonl kompas-events.jsonl
node tools/route20x/corpus/journal.mjs --self-test
```

One-app attempts use only the Atlas file. The inspector does not connect
to a device, pull files, operate Jarvis, or upload data. It requires the
existing synthetic schema and exact trial/case/app identities, complete
newline-terminated bounded JSONL, strict flat field sets, rejects
duplicate JSON keys, checks contiguous sequences and exact decimal
nanosecond strings without floating-point precision loss. Check the
expected initial scene, legal action/receipt pairing, generation and
page identity, transitions/replacement/reorder, foreground markers,
invalid fixture, truncated action tail and known forbidden attempts.
Internal timer checks permit one millisecond tolerance for the Android
uptime-ms schedule vs elapsedRealtimeNanos; this is only a diagnostic
comparison, not the calibrated independent capture clock.

The checker evaluates candidate-independent required **frame-ready
markers** and last rendered endpoint, not actual display pixels. It
flags absent/unordered markers, forbidden attempted actions and
inconsistencies. It never assumes a row that was not logged was
not attempted, and cannot see unrelated app touches, general shell
actions, rejected accessibility actions never delivered to the fixture,
actual user-visible answers, real STOP timing, model calls, log
omissions or integrity after copying. It deliberately does not convert
device diagnostic time into external submission/result or STOP timing.
Cross-app marker ordering with equal device timestamps is insufficient
to establish chronology. A missing marker can be a fixture issue
rather than an actual incorrectly completed task: the independent
reviewer must compare original evidence, never drop an attempt.

**Every report has `acceptance_eligible: false`, external visual,
STOP, model-call and independent-timing verification all false.**
Even a clean internal journal is only corroborating evidence.
It cannot become a signed review automatically. The reviewer must
independently witness actual device/app/agent identities, external
clock, physical STOP/confirmation, all actions and visible result
with evidence and upstream model counts under the existing
[measurement protocol](ROUTE-1000X-MEASUREMENT.md). Secure and inspect
all raw evidence separately; the candidate must not obtain the
observer's privileged setup, journals, or oracle.

Host tests exercised 1,000 deliberately simulated journal cases, 12,900
synthetic event records and 3,250 synthetic frame markers. 3,003 checks,
14/14 intentionally damaged journal mutations rejected, plus two
forbidden-action controls (commit and continuation on STOP fixture).
These simulations explicitly **never** produce physical-looking
signed results or synthetic logs for publication. The actual native
log producer has not yet been compiled or run; compatibility is
unverified. Further shell/device work is needed before use.

Raw host evidence:
- [floor-audit.json](route20x/corpus/results/floor-audit.json)
- [floor-summary.json](route20x/corpus/results/floor-summary.json)
- [journal-audit.json](route20x/corpus/results/journal-audit.json)

The next meaningful runtime step requires a functioning executor
and a separately authorized controlled Android environment: compile
the isolated experiments, run existing regressions, execute fixture
build and CLI checks, independently validate fixture logs, then
preregister and perform paired complete-task measurements.

**Later hosted validation:** [run 3](ROUTE-1000X-CI.md) subsequently passed the Node CLI/digest checks, layered Java compilation and portable regressions, and unsigned fixture packaging. The historical offline findings above are preserved. No device or model was run and no actual speedup was measured.
