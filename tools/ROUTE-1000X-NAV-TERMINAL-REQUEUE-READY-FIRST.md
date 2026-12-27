# Rebased navigation terminal requeue: ready gate failed
[Workflow 52135237435](https://github.com/ithyme7/ai-knop/actions/runs/52135237435), job 161211155876 failed local-proof gate. Fresh synthetic seed 293354428, 16 ready pairs and eight controls, exact accepted experimental nav reference def4376bb47e2bc5c3fae02db9e568fceb50b8cc075eea28a5cb77ba7272a4b7 versus only one-requeue candidate 1f40b4a7725aa11ddbdb1769a433818b3ae1f76d45f69e0cd6165f78cf72a7d4. 32/32 independently correct ready tasks, 40/40 safety and all controls expected; reference 13/16 local zero-request terminals, candidate 15/16 (one fallback 0106 repeat). Synthetic task requests across ready cohort 3 -> 1. Full candidate local 16/16 required and not achieved. Keep all observed rows.

| Ready cohort | Reference observed ms | Candidate observed ms | Ratio |
|---|---:|---:|---:|
| All 16 paired ready | 24819.683416 | 8176.081175 | 3.035645x |
| Block 1 (reference then candidate) | 20093.145955 | 4087.331176 | 4.916x |
| Block 2 (candidate then reference) | 4726.537461 | 4088.749999 | 1.156x |

Large block imbalance; cannot attribute raw difference to one requeue or rule out emulator order/host load. Median per-arm observations 919.934 ms vs 481.597 ms; median pair ratio 2.055386. Sensitivity if the largest reference observation and its pair are removed (diagnostic only; not a new acceptance or primary estimate): 2.652850x. Do not select favorable subgroups. The uninstrumented run does not establish requeue activation. Not pinned 10.6, not genuine model/provider or physical speed. No promotion or installation. Compact witnessed rows in route20x/results/full-nav-terminal-requeue-ready-first.json.
