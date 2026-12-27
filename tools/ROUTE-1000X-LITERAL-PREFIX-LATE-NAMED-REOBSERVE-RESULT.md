# Extra late exact destination re-observation — paired native result
[Run 52123380923](https://github.com/ithyme7/ai-knop/actions/runs/52123380923), completed success. Exact verified preflight reference APK `3d41a6a2720fc7273d19bb4f9fbde6c6a6533003614d6cea75c26d74855b32e1`; late-named candidate `df47b5544c94176014000988fb851500959918f86d16c565e7f45ab09602db48`, source `a1b1abf510e16b50ea4147606b7422ec4182d54928db78e6990f4faf5fbf3889`, 184 compiled classes each. Seed 1619554760. All 34 expected native outcomes and 34 safety controls passed; both arms 8/8 navigation. All preregistered gates passed.

| Correct paired navigation | Reference ms | Candidate ms | Ratio | synthetic requests |
|---|---:|---:|---:|---:|
| 8 total | 26128.670 | 15297.641 | 1.70802 | 8→5 |
| 4 first | 13009.463 | 8236.739 | 1.57944 | 5→5 |
| 4 repeat | 13119.208 | 7060.902 | 1.85801 | 3→0 |
| 3 structural repeat | 9042.440 | 5529.765 | 1.63523 | 3→0 |

Warm structural synthetic choices 1→0, named choices 1→0, fully correct zero-request structural warm paths 2→3. All navigation structural choices 6→5. Actual named review and STOP remain checked. Omitting any one navigation pair gives aggregate ratio range 1.52637–1.87208. The additional bounded late proposal re-observation has not yet been directly traced in the candidate; the improvement could include AVD scheduling variation and cannot all be allocated to this patch. A separate exact-source instrumentation study is needed for evidence of the additional budget in action.

This is an experimental advancement gate, no proof of 20×/1000×, no physical device/model calls, no production or handset change. Do not multiply relative ratios. Raw rows `tools/route20x/results/full-literal-prefix-late-named-reobserve-first.json`.
