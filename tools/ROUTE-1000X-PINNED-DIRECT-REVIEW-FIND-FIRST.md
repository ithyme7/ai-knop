# Direct unmodified 10.6 vs validated direct-only review, alternate wording
[Run 52123722897](https://github.com/ithyme7/ai-knop/actions/runs/52123722897), successful. Same exact pinned 10.6 APK `5dbd0c122ea6325db148f71d97182e1606559dd751dbaa601205552cfb03d44c` and independently accepted direct-only review candidate `853a21b9daba2068bb81a592e72eb39999562951455c998688e73e9f04f3441a`. Seed 905330757. Same actual alternate wording "Vind en open", real full APK on owned synthetic Android 35 AVD with independent fixture journal and UI observer. Both 8/8 correct navigation; 34/34 safety, candidate 17/17 expected outcomes, reference 15/17 (2 already-target local-proof mechanism controls correctly reached terminal through synthetic peer instead of expected local zero-request proof).

| Navigation pairs | 10.6 ms | Candidate ms | Ratio | synthetic requests |
|---|---:|---:|---:|---:|
| eight total | 28719.280 | 15145.972 | 1.89617 | 34→6 |
| four first | 16280.634 | 8228.877 | 1.97848 | 17→5 |
| four repeat | 12438.647 | 6917.095 | 1.79825 | 17→1 |
| three structural repeat | 9244.979 | 5739.992 | 1.61063 | 14→1 |
| two direct | 11429.206 | 2985.258 | 3.82855 | 6→0 |

Navigation structural choices 10→6, named choices 8→0; independently verified complete warm structural zero-request paths 0→2. Actual named approval retained. A fresh positive paired result directly versus the immutable baseline, not multiplication of prior ratios. Synthetic requests are not real model calls: zero actual provider calls and physical devices. No 20×/1000× result or production deployment. Raw rows `tools/route20x/results/full-literal-prefix-pinned-direct-review-find-first.json`.
