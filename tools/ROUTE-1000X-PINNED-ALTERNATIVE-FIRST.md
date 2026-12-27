# Pinned 10.6 exact alternative starts — failed original wording

[Run 52136396197](https://github.com/ithyme7/ai-knop/actions/runs/52136396197), job 161214893382, seed 161250800. Exact reference 10.6 commit d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3 unsigned APK `5dbd0c122ea6325db148f71d97182e1606559dd751dbaa601205552cfb03d44c` versus accepted experimental alternative-route APK `90c92b66188b043755994a19652b8d6c2c5ffa4826e6e5e995533de6c2f7adbd`. Same native renderer, independent visible review and journal, synthetic file peer. No actual model calls or physical devices.

| Metric | Pinned 10.6 | Candidate |
|---|---:|---:|
| Independent correct | 0/24 | 24/24 |
| Locally verified terminal | 0/24 | 24/24 |
| Safety controls | 24/24 | 24/24 |
| Synthetic task requests | 0 | 20 |
| Visible app lookup missing | 24/24 | 0 observed on successful tasks |
| Correct local zero-request revisits | 0/8 | 6/8 |

The unmodified reference submitted all 24 prompts, but the external observer saw app lookup missing in each; all had zero synthetic task requests, no attempted route dispatch and no final target. Baseline cleanup times are **not successful task latency**. Candidate two revisits required one synthetic request (case-0006 A and case-0007 B); thus even the candidate all-revisit-zero gate failed. No paired speed ratio for any cohort. Same seed diagnostic replay using equivalent previously accepted wording `Vind en open ...` on both arms; original result remains independently visible and must not be overwritten.
