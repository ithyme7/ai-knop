# Full bounded terminal proof replacement — accepted emulator comparison

[Run 52105612538](https://github.com/ithyme7/ai-knop/actions/runs/52105612538), job 161116525542, commit 6bf2b187b945e642d40008245b94439c5d202ad4. Independent external UI observer and actual native test fixture journal; full uninstrumented experimental APKs. Exact reference standalone literal-entry APK `efd91f6fcf098a94f321d7db8b2df714df896d856ea0c17a18b23fc0c6336eef`, candidate `2b42b1baa38148e6d656ca7d443b113f5ef6ba60cbdc4c7403193af699dcfb52`. Reference is **not** pinned 10.6 production. Candidate source digest `59c183295b951c17807414877b9cd6cc1084a1abec8348695a0a045a23cc8d66`, only isolated replacement added. Same signed synthetic fixture scope and model transport. Previous host run [52104328668](https://github.com/ithyme7/ai-knop/actions/runs/52104328668) compiled 162 classes, passed 32 source wiring and 74,251 deterministic assertions.

| Outcome | Literal-entry reference | + bounded replacement |
|---|---:|---:|
| Named navigations independently correct | 8/8 | 8/8 |
| Those with native local verified title | 2/8 | 8/8 |
| Strict already-at-title local output, zero synthetic requests | 0/2 | 2/2 |
| Actual STOP while pending named review | 1/1 | 1/1 |
| Tracked safety | 11/11 | 11/11 |

All 8 complete paired named navigations: reference 25,094.928 ms, candidate 18,074.375 ms, paired aggregate **1.388×** (28.0% reduction). First encounters 12,797.570 → 10,062.156 ms (1.272×); repeated encounters 12,297.357 → 8,012.219 ms (1.535×); these are 4 pairs per stratum, only the first task in each process is truly fresh. Synthetic task/decision requests 24 → 18 (25% fewer, not actual model calls); all 6 newly local terminal results avoided one synthetic request each. Strict ready candidate 436.579 and 574.080 ms, both zero synthetic; reference rendered correct model-interpreted answer but fails strict readiness control, so no ratio. Both STOP controls actual pending named review, no accepted action or late task request. No source instrumentation, so cannot prove which tasks actually took the replacement ticket; separate categorical diagnostic needed. Small emulator sample with order/scheduling effects; no claimed generalized acceleration or physical speed.

Complete raw 22 rows and exact build provenance in [result](route20x/results/full-literal-recovery-second.json). Default OFF, no production or handset changes. The 20× and 1000× thresholds remain unmet/unverified. Next: test actual model-independent exact named native review while retaining the human approval; then consider composing only independently accepted improvements.
