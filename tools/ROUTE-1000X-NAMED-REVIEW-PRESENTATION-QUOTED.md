# Named review presentation same seed: exact shell argument correction passed

[Run 52141259576](https://github.com/ithyme7/ai-knop/actions/runs/52141259576), job 161230555457, seed 2030021659. Same exact signed fixture and APK source digests as first and diagnostic failures; only the ADB argv construction was corrected to quote arguments exactly once. Reference APK `90c92b66188b043755994a19652b8d6c2c5ffa4826e6e5e995533de6c2f7adbd` vs candidate `218b24651f45266b9cb1be7bfa57183824a505251d120c87b522a3268fc641c5`.

40/40 independently correct and 40/40 safety controls passed; all 8 explicit direct named STOP controls: visible exact unapproved review, no fixture action/attempt, no late result, idle restored. All 16 positive task pairs correct and locally verified in both arms. 11→10 synthetic task requests. Direct 8 pairs 0→0 requests. The predeclared gate passed; earlier incomplete observer runs are preserved, not reclassified.

| Positive task cohort | Pairs | Reference s | Candidate s | ratio |
|---|---:|---:|---:|---:|
| all | 16 | 39.991315 | 25.705879 | 1.555726 |
| direct | 8 | 16.225683 | 9.595803 | 1.690915 |
| structural | 8 | 23.765631 | 16.110075 | 1.475203 |
| first | 8 | 22.413131 | 13.435820 | 1.668163 |
| repeat | 8 | 17.578183 | 12.270059 | 1.432608 |

All 16 pairs, before review 23.727161807→13.011213697 s; scripted review-to-approval 6.016478159→5.741383069 s; after approval 10.247674655→6.953281791 s. Max intentional delay reduction 315ms per positive task (5.040s aggregate if exercised all 16). Observed before-review change 10.715948110 s exceeds that; other variation necessarily contributed. Block 1 25.142651111→12.890536789 s (~1.950×; 7→5 requests); block 2 14.848663510→12.815341768 s (~1.159×; 4→5 requests). No causal attribution of entire timing ratio, no multiplication with other ratios, no timing claim vs pinned 10.6. No actual model calls or physical device runs. Fresh seed replication uses same scope and original unchanged gate. See numerical projection `tools/route20x/results/named-review-presentation-quoted.json`.
