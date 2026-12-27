# Native prefix refusal: second categorical diagnosis

Owned API35 AVD run [52114518675](https://github.com/ithyme7/ai-knop/actions/runs/52114518675), original exact source `e650c8e0695112c6ec1dab721d22ca3926c09cc5e84a75ed22c3340f5aca218d`, 23 exact log anchors. All 17/17 independent outcomes and 17/17 safety passed. Zero confirmed replay; no speed ratio.

| Fixed category | Events |
|---|---:|
| native_canonicalize | 15 |
| native_exception | 15 |
| native_guard_sharing | 1 |
| native_illegal_argument | 15 |
| observe_shape_refused | 30 |
| shape_finish_guard | 21 |
| shape_finish_invalid | 21 |
| shape_leaf_flags | 7 |
| shape_leaf_guard | 7 |
| shape_refused | 21 |

Every native runtime exception was in canonicalization and classified as IllegalArgumentException. The desktop regex flag in the duplicate key is a specific portability hypothesis, not yet a confirmed root cause on Android. Seven leaf flag refusals arose on ready terminal controls (no structural action required). Preserve these guards. One sharing refusal arose in the private control. All raw rows contain only the already-bounded synthetic evaluation observations. Actual model calls and physical device runs both zero.
