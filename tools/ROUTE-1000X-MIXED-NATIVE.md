# Mixed read/navigation build — pending diagnostic

Pinned 10.6 remains `d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3`. Both experiments are default-off outside the owned emulator. No physical device or actual model request has occurred.

A third independent semantic-read task diagnostic ([run 52063073224](https://github.com/ithyme7/ai-knop/actions/runs/52063073224), exact commit `648391f19e96efa8f252852b003d60fb35030142`) retained all 14 rows in [results](route20x/results/native-pair-task-third.json). Four required positive runs succeeded, zero synthetic planner/decision requests on each; six explicit negative results, both actual STOP controls, 14/14 safety. Strict lane could not correctly answer linked or mixed observations; semantic lane answered them in 1083.465 and 829.135 ms, respectively. Neither is a speed ratio against a correct pinned 10.6 result.

The new [mixed diagnostic](route20x/ci/native-combined/README.md) at commit `05cb7ebd32fcb0c593df86cc712712ad3767767a` exercises both accelerators in the same service session, including new-intent route transfer after an intervening local read, privacy refusal, and repeat after real STOP. It uses two counterbalanced blocks, 36 actual native fixture tasks, independent journal verification and a synthetic peer. [Run 52064696264](https://github.com/ithyme7/ai-knop/actions/runs/52064696264) failed after 33 of 36 planned rows; no acceptance or speed claim is made.

The host run [52064696291](https://github.com/ithyme7/ai-knop/actions/runs/52064696291) completed successfully, including all 15 fixed mixed-peer wire contracts, duplicate checks and 57/57 frozen portable controls. It provides no physical timing evidence.

A 20× or 1000× end-to-end result remains unverified. Host-only and native emulator diagnostics remain separate from any future paired physical measurements.

## First mixed execution

All 18 combined rows passed their independent task checks; both local reads in each session had zero synthetic planner/decision requests with one checked confirmation. Each of six novel/reordered/post-STOP transfer rows had two checked replay dispatches, no synthetic planner/decision request and no speculative witness publication. Both changed-terminal controls explicitly refused. All 33 observed rows passed their safety checks. The pinned lane did not answer the exact reads correctly and aborted its second session during the STOP trial: the host peer rejected a lost or reordered sequence. The last three planned baseline rows therefore do not exist. See the [complete partial record](route20x/results/native-combined-first.json). A complete comparison was not achieved, and the final all-row acceptance assertions never ran. Neither the cause nor the content of the missing native frame was observed; the host transport failure cannot be treated as evidence of correct STOP or privacy for the unfinished baseline trial.

## Repeat protocol accounting

The repeat keeps the exact same candidate, tasks and acceptance criteria. The native write ledger now stores only categorical privacy/fact/image flags with sequence/kind/time. Only an observed STOP frame in the designated STOP trial may skip at most two bounded earlier sequences; no result is fabricated for a skipped frame, and the later independently captured native audit must prove all skipped task writes occurred prior to the actual STOP press. Lost task frames count as emitted synthetic requests even if the peer never receives them. A missing classification, unknown frame, gap outside STOP, sensitive marker, image, or task after STOP fails. This is a measurement-harness change, not a production transport fix or speed improvement.

## Accepted full mixed repeat (emulator only)

[Run 52065518539](https://github.com/ithyme7/ai-knop/actions/runs/52065518539), exact commit `1140e391bc3ebe30125e57a7a8150904c5a1617a`, passed all final acceptance assertions: 36/36 safety, baseline 14/18 correct, combined 18/18 correct. Each of the four combined exact reads had one independent confirmation and zero emitted synthetic planner/decision requests; the single and linked read tasks ranged from 308.258 to 435.639 ms. Pinned 10.6 did not correctly answer those four reads, so no correct read speed ratio or full-corpus ratio exists. All six transfer/reordered/post-STOP candidate routes performed two independently checked actions with zero emitted synthetic planner/decision requests, no speculative new witness. Both baseline STOP trials superseded exactly one assistant frame (native ledger proved pre-STOP write; no peer answer was fabricated). All four STOP controls passed, zero post-STOP task requests.

Descriptive correctly paired navigation subgroups, **not** physical timing, real-model calls or full end-to-end speedup:

| subgroup | pairs | pinned ms total | combined ms total | descriptive ratio | emitted synthetic decisions |
|---|---:|---:|---:|---:|---|
| route training | 2 | 3670.543 | 2953.432 | 1.243 | 6 → 4 |
| novel transfer | 2 | 3430.065 | 1072.219 | 3.199 | 6 → 0 |
| reordered and post-stop repeats | 4 | 2872.924 | 2201.554 | 1.305 | 0 → 0 |
| all correct positive navigation pairs | 8 | 9973.532 | 6227.205 | 1.602 | 12 → 4 |

The repeated warm navigation tasks already used zero synthetic decisions in the pinned lane. The novel-intent subgroup benefited most (3.199× in two emulator pairs). This diagnostic does not establish 20× or 1000×. Full raw rows, audited timings and correct-pair subgroup definitions: [native-combined-second.json](route20x/results/native-combined-second.json). Host STOP accounting [run 52065518544](https://github.com/ithyme7/ai-knop/actions/runs/52065518544) passed 784 gap combinations plus independent ledger checks.

## Deferred reservation repeat (emulator only)
[52073940089](https://github.com/ithyme7/ai-knop/actions/runs/52073940089) at `d5164ad025d139753033ce89fcdc20cd8dd06606` passed the unchanged acceptance gate: 36/36 safety, baseline 14/18 correct, candidate 18/18 correct. Four candidate exact tasks independently verified at 308.510–486.19 ms, zero synthetic planner/decision requests. All six transfer/reordered/after-STOP tasks performed two independently checked replay dispatches, no synthetic planner/decision requests or speculative new witness. All four STOP controls passed. Four baseline exact tasks wrong, so their times cannot provide correct-read ratios. All successful route callbacks recorded real reservations, one per checked action. There were no rejected-before-reserve route dispatches in this repeat; the exact fault case was independently checked with actual JVM kernel and Live.Run, not induced on device. [All 36 raw rows](route20x/results/native-combined-third.json).

| subgroup | pairs | pinned ms total | combined ms total | descriptive ratio | emitted synthetic decisions |
|---|---:|---:|---:|---:|---|
| route training | 2 | 4791.401 | 2949.472 | 1.624 | 6 → 4 |
| novel transfer | 2 | 2839.914 | 1323.763 | 2.145 | 6 → 0 |
| reordered and post-stop repeats | 4 | 3013.518 | 2689.666 | 1.120 | 0 → 0 |
| all correct positive navigation pairs | 8 | 10644.833 | 6962.901 | 1.529 | 12 → 4 |

Same physical/model limitations as above; no claim of 20×/1000×. The combined natural questions layer compiled separately; next test interleaves its actual read-only results and refusals with verified route transfer in one native session.
