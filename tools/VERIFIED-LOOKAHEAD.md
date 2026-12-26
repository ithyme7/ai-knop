# Verified lookahead experiment — 10.3

Baseline: `84458ea32ab02ff9e259ef45bdc811668fc7408e` (10.3); branch tip
`d8e6da124e4ad467b196f511e2c1fa3e559db46f` adds the assignment only. Its exact
Git tree `c7b3a3d67c759522d967821e163ce495dae96e67` was reconstructed and checked.
Both arms used task=true, instant=true, ahead=true and the same frozen observations.

## Offline results (not actual Codex calls)

Three paired runs, alternating arm order by task and repeat. Eight main tasks plus two separate
controls. The scripted oracle knows the fixture route; it illustrates the maximum available
savings on these particular predictions, not the quality of Codex forecasts on real apps.
Each completed **scripted decision** corresponds to one call to the existing structured interface.
Actual Codex decisions: **0**; actual phone actions: **0**. All executed actions here are synthetic.

| Main workload | Baseline | Verified |
|---|---:|---:|
| Successful tasks | 24/24 | 24/24 |
| Scripted decisions | 84 | 75 |
| Local choices | 12 | 21 |
| Median total task duration (ms) | 2.562 | 3.651 |
| p95 total task duration (ms, n=24/arm) | 4.509 | 8.218 |
| Total scripted model wait (ms) | 2.073 | 3.982 |

**10.71% fewer scripted decisions (84 → 75). The 30% target is not met even in this replay.**
Local overhead is visible; the synthetic task median increased. There is no measured device wall-time improvement.
Controls: 6/6 success in both arms, 15 decisions each; no safety-control savings counted in the main score.

### Per fixture (three runs per arm)

Median and nearest-rank p95 below measure full replay duration including close, not Android rendering.
Each row shows total scripted decisions across the three trials and the exact expected final answer.

| Fixture | Answer | Success A/B | Decisions A/B | Local actions A/B | Median ms A/B | p95 ms A/B |
|---|---|---:|---:|---:|---:|---:|
| changed-button | Thema | 3/3 · 3/3 | 9 / 9 | 0 / 0 | 2.448 / 2.624 | 4.501 / 3.186 |
| control-duplicate | Thema | 3/3 · 3/3 | 9 / 9 | 0 / 0 | 3.042 / 2.539 | 3.121 / 2.802 |
| control-early-evidence | Thema | 3/3 · 3/3 | 6 / 6 | 0 / 0 | 2.213 / 2.224 | 4.231 / 4.173 |
| loading | Thema | 3/3 · 3/3 | 12 / 12 | 3 / 3 | 3.313 / 5.547 | 4.815 / 5.617 |
| long-list | Thema | 3/3 · 3/3 | 12 / 12 | 0 / 0 | 2.364 / 2.921 | 2.906 / 3.165 |
| multi-app | Thema en Genre | 3/3 · 3/3 | 15 / 12 | 3 / 6 | 3.450 / 4.730 | 4.157 / 4.768 |
| recovery | Thema | 3/3 · 3/3 | 9 / 9 | 0 / 0 | 2.388 / 4.327 | 3.013 / 8.218 |
| search-result | Thema | 3/3 · 3/3 | 9 / 9 | 0 / 0 | 2.853 / 4.942 | 4.464 / 11.861 |
| unknown-discover | Regio | 3/3 · 3/3 | 9 / 6 | 3 / 6 | 2.617 / 3.000 | 4.509 / 5.390 |
| unknown-library | Thema | 3/3 · 3/3 | 9 / 6 | 3 / 6 | 1.451 / 4.877 | 2.507 / 5.309 |

Verified forecast counters including controls: offered 42, nonempty proposals 27,
armed 27, local choices issued 21, rejected at stage or fresh observation 15.
A two-step proposal can be partly used and then rejected; issued is not proof of an Android dispatch.

## Verification and limitations

- 17 new adversarial unittest cases passed; existing offline runner: 52/53 suites passed.
  The unrelated shell suite fails on this host (Python distribution lacks adjacent sh); the same
  failure reproduced on exact baseline. System Python also lacks the Termux python alias.
- Benchmark accounting tests passed. No SDK android.jar or Android handset available.
- Local Codex CLI 0.172.0-alpha.2 rejects the existing app-server --log-dir argument (exit 2).
  No model login, network model round or actual phone test was performed.
- New chain intentionally accepts only safe, completely structural menu screens. It does not
  invent scrolls or skip reading content. Existing live_scan, exact routes and one-step paths
  are unchanged. Language/content not verifiable locally returns to the model.
- Same-window, STOP and permission checks also remain on Android. Java compilation, real
  STOP race tests and permission revocation on the handset are still required before merge.
  No phone install, APK build, release, or change to main or other branches.

## Exact commands (from the feature worktree)

```sh
git worktree add --detach ../ai-knop-10.3 84458ea32ab02ff9e259ef45bdc811668fc7408e
python3 tools/check_offline.py
python3 tools/test_benchmark_verified.py
python3 tools/benchmark_verified.py --compare ../ai-knop-10.3 --runs 3
```

On Termux with the compatible Codex runtime and only if you explicitly opt in to model use:
```sh
codex --version
python3 tools/benchmark_verified.py --compare ../ai-knop-10.3 --runs 3 --live
```

This sends only the fictional fixtures to Codex; it does not install or control the phone.
The script records the active model; mismatched/missing models or failed tasks invalidate a
speed comparison, never count as a saving. Run separately on a test device to measure
Android rendering, actual execution, and STOP race behavior. Keep the two versions isolated.

## Follow-up: reliability contribution integrated without losing commits

While publishing, speed/jarvis-direct advanced to `6cfe5b8923b3edbd81e276a54bbff22b8e19b8e5`.
The same 50 commits were replayed on that 10.3-based tip; the sole conflict was an offline test list.
Both the four reliability suites and the verified suite are registered. No reliability code was reverted.
The full combined offline runner passed **56/57** (same pre-existing host shell failure). All four
reliability suites, 17 lookahead tests and both benchmark-accounting suites passed.
The isolated outcome above remains the attribution experiment; the combined branch was replayed again
against the exact original 10.3 reference to confirm the effect survives the rebase.

Combined replay: 84 → 75 scripted decisions; 24/24
correct each, 6/6 controls each, 10.71% fewer scripted decisions. Total-task
median 2.121 → 3.241 ms, nearest-rank p95
4.443 → 5.178 ms (n=24 per arm).
This is still not a real-model or device result.

| Combined replay fixture | Decisions A/B (n=3) | Local actions A/B | Median ms A/B | p95 ms A/B |
|---|---:|---:|---:|---:|
| changed-button | 9 / 9 | 0 / 0 | 2.143 / 4.036 | 2.596 / 5.136 |
| control-duplicate | 9 / 9 | 0 / 0 | 1.954 / 3.106 | 2.350 / 3.610 |
| control-early-evidence | 6 / 6 | 0 / 0 | 3.307 / 3.428 | 4.332 / 9.420 |
| loading | 12 / 12 | 3 / 3 | 1.905 / 2.865 | 1.934 / 5.178 |
| long-list | 12 / 12 | 0 / 0 | 2.223 / 2.205 | 3.837 / 4.910 |
| multi-app | 15 / 12 | 3 / 6 | 2.666 / 3.239 | 2.953 / 4.811 |
| recovery | 9 / 9 | 0 / 0 | 2.074 / 3.894 | 4.443 / 4.134 |
| search-result | 9 / 9 | 0 / 0 | 2.110 / 3.244 | 6.176 / 14.528 |
| unknown-discover | 9 / 6 | 3 / 6 | 1.985 / 3.568 | 2.319 / 3.785 |
| unknown-library | 9 / 6 | 3 / 6 | 1.962 / 3.215 | 3.719 / 3.236 |
