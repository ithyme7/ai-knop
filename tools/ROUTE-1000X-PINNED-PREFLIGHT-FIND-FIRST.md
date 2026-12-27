# Direct unmodified 10.6 vs preflight — all positive navigation valid, full gate failed

[Run 52122476271](https://github.com/ithyme7/ai-knop/actions/runs/52122476271), seed 1350078622. Same actual alternate wording "Vind en open", exact immutable unmodified 10.6 source and APK `5dbd0c122ea6325db148f71d97182e1606559dd751dbaa601205552cfb03d44c` (156 classes); exact previously witnessed preflight APK `3d41a6a2720fc7273d19bb4f9fbde6c6a6533003614d6cea75c26d74855b32e1` (184 classes). Full owned Android 35 AVD, not a physical handset. Both arms 8/8 independently correct and safe navigation, all 34/34 safety controls passed. Reference 15/17 expected; candidate 16/17. One candidate already-at-target control returned a correct terminal through the synthetic peer instead of the required zero-request local proof. Reference did this for both ready controls. The original full gate failed; neither hide nor reclassify this result.

| Independent positive navigation | 10.6 ms | Candidate ms | Ratio | synthetic requests (ref→cand) |
|---|---:|---:|---:|---:|
| all eight | 29734.934 | 18034.322 | 1.64880 | 34→5 |
| four first | 17786.839 | 10240.936 | 1.73684 | 17→5 |
| four repeat | 11948.095 | 7793.385 | 1.53311 | 17→0 |
| three structural repeats | 9046.084 | 6124.722 | 1.47698 | 14→0 |

All navigation structural choices 10→5; named synthetic choices 8→0; independently verified complete warm structural zero-request paths 0→3. All candidates retained actual named approval. These navigation observations are valid positive pairs, but the complete experimental acceptance gate failed. Ready controls were independently correct terminals, no additional actions or unauthorized review, but did not meet the stronger local-mechanism criterion for the indicated arms. No real model calls or physical devices, no 20×/1000×. Do not combine with other ratios. Raw rows `tools/route20x/results/full-literal-prefix-pinned-preflight-find-first.json`.
