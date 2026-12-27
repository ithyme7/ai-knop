# Direct comparison with unmodified 10.6: alternate wording, independent success

[Run 52120204732](https://github.com/ithyme7/ai-knop/actions/runs/52120204732). Unmodified pinned 10.6 source `d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3`, unsigned APK `5dbd0c122ea6325db148f71d97182e1606559dd751dbaa601205552cfb03d44c`; isolated reobservation candidate APK `19b754ad355480b5689754d95fab31b26514ca3f88b2f3dd3ffbc33910f19872` (not later preflight candidate). Both arms actually submit the same alternate explicit `Vind en open ... in Routeproef Atlas.` wording. Original Open wording failed separately in 52119206449; no measured ratio for that wording. Owned API35 AVD, exact independent fixture, actual approval and native accepted action journal plus terminal proof. Same synthetic peer on both arms, no actual provider calls or physical device runs.

| Matched navigation | Ref ms | Candidate ms | Ratio | Ref / candidate task requests | Ref / candidate structural choices |
|---|---:|---:|---:|---:|---:|
| First (4) | 15101.271 | 7862.204 | 1.921 | 17 / 5 | 5 / 5 |
| Repeat (4) | 11417.895 | 7370.528 | 1.549 | 17 / 2 | 5 / 2 |
| Total (8) | 26519.166 | 15232.733 | **1.741** | 34 / 7 | 10 / 7 |

Both 8/8 correct navigation, 34/34 independent safety outcomes; candidate 17/17 expected outcomes, baseline 15/17. Baseline already-at-target controls were safe and observed results but did not satisfy the separate local/no-request mechanism requirement (2 requests each); keep as marked failures of that control, not a wrong destination claim. Neither baseline navigation had local terminal proof under the selected mechanism; candidate 8/8. Candidate case-0003 repeat two actual structural actions and no synthetic task request after cold with two structural choices. Synthetic task requests reduced 79.4%; no inference of real provider-call reduction or 20×/1000× end-to-end. One seed, eight pairs and counterbalanced session order; report descriptive timing only.
