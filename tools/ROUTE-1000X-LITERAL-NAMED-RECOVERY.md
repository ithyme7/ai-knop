# Full local named review + bounded terminal replacement

[Run 52109469857](https://github.com/ithyme7/ai-knop/actions/runs/52109469857), commit 130314e57aba8b5ea972788a93964f3b58f89a72, job 161128845048, success. Owned API35 AVD. Reference exact accepted local named review APK 9c27164934c2d316740f718230c1d3d17d71432996750dc778cfbf8667f84b16, 165 classes. Candidate 431c2bd3359533ac03ed78400a11e3b3e20715e84c41ece6b79ad7fc4df0bb5b, 167 classes, source digest ec51cce5705f3deb42ed06dee123b231c20d871c7d47b5bc473e711a94db52b9. Original manifest and transport identical, same independently graded synthetic tasks and actual target-review observer. [Raw result](route20x/results/full-literal-named-recovery-first.json).

| Eight named navigation pairs | Reference | Candidate |
|---|---:|---:|
| Independently correct | 8 | 8 |
| Actual target action without observed synthetic named choice | 7 | 8 |
| Visible locally verified terminal | 3 | 8 |
| Synthetic task requests | 16 | 10 |
| First four tasks (ms) | 17817.770 | 9399.879 |
| Repeat four (ms) | 10635.631 | 8391.507 |
| All eight (ms) | 28453.401 | 17791.386 |

1.599x descriptive aggregate (37.5% less elapsed time), first four 1.896x/repeat 1.267x. One first reference task took 7857ms; scheduling and order noise may affect ratios, so do not ascribe all timing difference to proof recovery. In two candidate one-action tasks zero synthetic requests; both ready controls locally verified without requests in 496.713 and 483.504ms (reference one of two). Actual review STOP, duplicate and private controls pass in both. All 26/26 safety expectations and 13/13 candidate outcomes (reference 12/13; strict ready control). No internal retry trace in this uninstrumented comparison; standalone categorical diagnostic is separate. Not a comparison against production pinned 10.6 or a real model/device; do not compound ratios. No physical 20x/1000x claim.
