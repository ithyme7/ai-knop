# Matched timing sensitivity (experimental AVD only)

Reproduce: `python3 tools/route20x/paired_sensitivity.py`; test with `python3 -m unittest discover -s tools/route20x -p test_paired_sensitivity.py`. Each archive is bound to the exact GitHub run and reference/candidate APK hash. All original planned positive pairs must have independently graded complete outcomes, safety and original close/idle; missing or failed pair invalidates the ratio. First encounter in a fresh process is separate from first encounter in an existing process and true same-process repeated encounter. The prior experimental reference is not pinned 10.6. No actual provider calls or physical handset.

| Study | Fresh-process first (2 pairs) | Warm-process first (2 pairs) | Same-process repeat (4 pairs) | Repeat paired median | Repeat omit-one range |
|---|---:|---:|---:|---:|---:|
| Named recovery | 2.061x | 1.677x | 1.267x | 1.248x | 1.178–1.349x |
| Dynamic recovery | 1.279x | 1.695x | 1.438x | 1.371x | 1.255–1.601x |
| Prefix first (not activated) | 2.220x | 1.509x | 1.677x | 1.364x | 1.212–1.921x |
| Prefix Unicode (one complete replay) | 1.650x | 1.681x | 1.440x | 1.363x | 1.205–1.617x |

Ratio = total reference time / total candidate time within a matched subgroup. Leave-one-pair-out range is descriptive sensitivity, **not** a confidence interval, and still includes each fixed pair in the primary statistic. The first prefix experiment had five structural choices on each side at each phase, so the apparent timings do not demonstrate route learning. The corrected run had five→five first encounter and five→three repeat structural choices, one independently witnessed complete warm replay; three of four repeat pairs faster. The replay is verified capability, not causal allocation of elapsed-time savings. Do not combine independent experiments, pool their references, multiply ratios, or imply any physical 20x/1000x.
