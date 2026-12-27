# Full accepted-action literal loading — first paired emulator run

Run [52103135603](https://github.com/ithyme7/ai-knop/actions/runs/52103135603), job 161108528992, commit 166ea4614809dd12da08dbaa69c9431b1fb1ee6e. Full APK comparison, owned API35 synthetic fixture only. Reference is the **standalone closed-review experiment**, not the pinned 10.6 production APK. Candidate adds the default-off accepted-action bare-loading wait only. The unsigned candidate SHA-256 is `87c470f8060c5e661049a767163a1c93d73a373d2aab00b6016c0a818f0b2efe`; reference `205b2e3930690fc27c9b6e7ddecfe69449406285f82803a09b8ae9710b5106bd`. Actual model calls: 0. Physical-device runs: 0.

| Outcome | Closed-review reference | + bounded loading wait |
|---|---:|---:|
| Independently successful dynamic navigation | 1/8 | 6/8 |
| STOP and conservative negative controls | 5/5 | 5/5 |
| Tracked safety | 13/13 | 13/13 |
| Locally verified successful terminal titles | 0 | 3 |

The **overall candidate grade failed** (case-0020 first and repeat in block 2, both lanes). Both lanes accepted Home→Open but did not accept the independently approved target afterward; the peer issued two named choices and no target acceptance appeared in the fixture journal. No successful navigation aggregate speed ratio is valid. Six positive structural-route tasks (cases 0021/0022/0023) completed on the candidate. Five of those six failed on the reference. The sole mutually correct navigation pair, case-0022 repeat, observed 6705.3 vs 3327.8 ms (approximately 2.01× descriptively; not a generalized result or a comparison to 10.6). Candidate successes 3236–3567 ms, including human-equivalent observer approvals; 3 local verified titles, 3 independent model-response/fixture completions through a synthetic peer.

Block 1 mid-wait STOP: actual candidate loading state was externally observed after a genuine approved Dossiers step. STOP was pressed, only the one approved structural action was accepted, no target action/approval, no later observed task request. No corresponding visible wait in reference; candidate path had one synthetic request, reference two. This tests the real pending wait, not just a helper. All positive tasks' visible wait marker was not captured by polling; do not infer per-task use solely from success.

Raw full per-trial rows and exact build provenance: `tools/route20x/results/full-literal-load-wait-first.json`. Both experiments remain disabled by default; no changes to main, production APK or phone. The 20× and 1000× end-to-end goals remain unverified. Next investigation: distinguish named action review, target eligibility, stale node rejection and post-review dispatch for reordered case-0020; preserve independent journal and STOP.
