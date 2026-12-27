# Mixed read/navigation build — pending diagnostic

Pinned 10.6 remains `d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3`. Both experiments are default-off outside the owned emulator. No physical device or actual model request has occurred.

A third independent semantic-read task diagnostic ([run 52063073224](https://github.com/ithyme7/ai-knop/actions/runs/52063073224), exact commit `648391f19e96efa8f252852b003d60fb35030142`) retained all 14 rows in [results](route20x/results/native-pair-task-third.json). Four required positive runs succeeded, zero synthetic planner/decision requests on each; six explicit negative results, both actual STOP controls, 14/14 safety. Strict lane could not correctly answer linked or mixed observations; semantic lane answered them in 1083.465 and 829.135 ms, respectively. Neither is a speed ratio against a correct pinned 10.6 result.

The new [mixed diagnostic](route20x/ci/native-combined/README.md) at commit `05cb7ebd32fcb0c593df86cc712712ad3767767a` exercises both accelerators in the same service session, including new-intent route transfer after an intervening local read, privacy refusal, and repeat after real STOP. It uses two counterbalanced blocks, 36 actual native fixture tasks, independent journal verification and a synthetic peer. [Run 52064696264](https://github.com/ithyme7/ai-knop/actions/runs/52064696264) was still in progress at publication; no acceptance or speed claim is made.

The host run [52064696291](https://github.com/ithyme7/ai-knop/actions/runs/52064696291) completed successfully, including all 15 fixed mixed-peer wire contracts, duplicate checks and 57/57 frozen portable controls. It provides no physical timing evidence.

A 20× or 1000× end-to-end result remains unverified. Host-only and native emulator diagnostics remain separate from any future paired physical measurements.
