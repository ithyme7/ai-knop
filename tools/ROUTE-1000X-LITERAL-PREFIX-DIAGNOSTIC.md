# Exact prefix first categorical diagnosis

GitHub Actions [52113365777](https://github.com/ithyme7/ai-knop/actions/runs/52113365777), owned API35 synthetic fixture only. Original exact candidate source `e650c8e0695112c6ec1dab721d22ca3926c09cc5e84a75ed22c3340f5aca218d`; log-only diagnostic recorded 25 anchors and `a01f396671db8bb7421d76c639ae192e0eff7e32e9a457fde25f06f2e4c0be77` diagnostic source.

All 17/17 outcomes and 17/17 safety controls passed; no confirmed replay. No timing ratio: diagnostic changes instrumentation and has no paired reference. Actual model calls and physical device runs both zero.

| Fixed category | Count |
|---|---:|
| native_exception | 15 |
| native_node_guard | 1 |
| observe_context_refused | 1 |
| observe_shape_refused | 31 |
| shape_finish_guard | 18 |
| shape_leaf_guard | 4 |
| shape_refused | 18 |

Refusal categories repeat across scans, so these are **events**, not counts of tasks or causes. The 15 native runtime exceptions have no recorded exception type/stage; four leaf refusals lack subreason. A follow-up diagnostic on the same immutable pre-instrumentation source categorizes only exception type, stage and fixed refusal groups, without message, stack, content, position or digest. It does not weaken guards or authorize physical speed claims. The cleanup patch is separately host-tested and is not included in this immutable diagnostic.

Raw bounded synthetic rows: `tools/route20x/results/full-literal-prefix-diagnostic-first.json`.
