# Android-portable exact prefix: first independently witnessed replay

[Full paired run 52115785546](https://github.com/ithyme7/ai-knop/actions/runs/52115785546), job 161149058053, commit a37cf736430112519b565450d4a86ea805a774fd, exact prior recovery reference `431c2bd3359533ac03ed78400a11e3b3e20715e84c41ece6b79ad7fc4df0bb5b`, candidate `07078695724d843a3756e5a3ae1a181cb6a2661c931e32d53ffb9887b4281154`, source `5ff7e65c7a095038c50ee3f6a0773fc586ab9268f2647014ede1e610c7822539`, 180 classes. The separate API35 runtime probe confirmed `desktop_regex_pattern_syntax_exception` and 164 fixed-label controls, validating the portability diagnosis. On the host, 66,652 Unicode controls and 155,009 total state/shape/recovery controls passed twice, 176 Android classes and 8 source assertions.

**34/34 expected outcomes and 34/34 safety, all 8 navigation pairs both correct, actual reviews/STOP/changed-prefix/duplicate/private/ready controls preserved.** One independently witnessed learned warm path (block 1 case-0001, one structural action), training used one synthetic structural choice and repeat used zero task requests. Reference repeat used two task requests (one structural choice); candidate repeat kept separate actual named approval and independently verified terminal. Candidate replay also reduced case-0003 repeat from two to one structural choice, but no complete independent zero-request replay there. Case-0002 still used two. All results are fixture-specific; no real inference.

| Phase | Reference ms | Candidate ms | Descriptive ratio | Synthetic requests | Structural choices |
|---|---:|---:|---:|---:|---:|
| first | 12601.842 | 7568.487 | 1.665x | 7 → 6 | 5 → 5 |
| repeat | 10437.467 | 7250.696 | 1.440x | 6 → 3 | 5 → 3 |
| navigation | 23039.308 | 14819.183 | 1.555x | 13 → 9 | 10 → 8 |

The independently witnessed one-step repeat was 2854.455 → 1665.356 ms versus the previous experimental APK, **1.714x**, zero observed synthetic requests instead of two. It is not representative of all tasks or actual provider time. Reference first-block totals have timing variability, not all improvement is attributable to route learning. Reference is not pinned 10.6. No physical 20x/1000x established.

## Separate same-source categorical diagnostic
[52115951010](https://github.com/ithyme7/ai-knop/actions/runs/52115951010), job 161149462598, exact same preinstrumentation source; 17/17 correct and 17/17 safety. 35 successful scene canonicalizations, no recorded native exceptions. Three publish events and two replay receipts, but no complete traced replay (some fresh preflight gates refused). No diagnostic timing ratio.

| Category | Observed events |
|---|---:|
| begin_ok | 6 |
| cached_offer | 4 |
| claim_ok | 2 |
| memory_observe_ok | 14 |
| named_receipt_ok | 4 |
| native_node_guard | 1 |
| no_cached_offer | 6 |
| observe_epoch_refused | 7 |
| observe_shape_refused | 1 |
| offer_sent_to_original_dispatch | 4 |
| preflight_ready | 12 |
| preflight_refused | 2 |
| preflight_scene | 2 |
| publish_no_session_or_named | 5 |
| publish_ok | 3 |
| publish_refused | 1 |
| replay_receipt_ok | 2 |
| scene_content_epoch | 2 |
| scene_missing | 1 |
| scene_window_epoch | 7 |
| session_aborted | 4 |
| session_rejected | 2 |
| shape_button_guard | 1 |
| shape_finish_guard | 7 |
| shape_finish_invalid | 7 |
| shape_leaf_flags | 6 |
| shape_leaf_guard | 6 |
| shape_ok | 35 |
| shape_refused | 7 |
| training_receipt_ok | 6 |

The seven window epoch refusals and two subsequent content-epoch/preflight refusals are the next concrete targets. Do not ignore these events: a bounded full re-observation with exact identity and current epoch is the proposed direction.

## Actual user policy command observation
[52116214202](https://github.com/ithyme7/ai-knop/actions/runs/52116214202), job 161150300800, two correct two-step navigation trials, no warm replay there. Actual editor verified and `routes wissen` submitted with zero peer frames, but exact app-owned notification was not observed within the bound. Failed closed before disabling/enabling tests. This is **not** evidence that the route command was ineffective or that erase worked. A reliable user-visible acknowledgement should be observable without relying on system Toast accessibility behavior; then retest whole policy sequence. No speed claims.

Actual model calls: 0. Physical device runs: 0. Raw bounded synthetic rows in `tools/route20x/results/`.
