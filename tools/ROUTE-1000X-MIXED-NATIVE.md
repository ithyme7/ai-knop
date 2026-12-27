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
