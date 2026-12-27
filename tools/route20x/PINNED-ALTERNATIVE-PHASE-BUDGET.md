# Pinned 10.6 alternate-start independent phase budget

Fixed same-seed `Vind en open ...` trial [52138642001](https://github.com/ithyme7/ai-knop/actions/runs/52138642001), 24/24 independently correct paired tasks, 48/48 safe, original all-revisit-zero gate **failed**. Numeric compact source rows read from actual independent observer and fixture journals; validator enforces exact source/APKs, all 24 pairs, path, input form, approval and clock consistency. No task filtered for timing. No actual model calls or physical device runs.

| Clock interval | Pinned 10.6 total ms | Candidate total ms | Candidate average ms |
|---|---:|---:|---:|
| Dispatch → independent review observed | 65,591.667295 | 36,347.417195 | 1,514.476 |
| Review observed → actual scripted approval dispatch | 9,367.937410 | 8,700.527200 | 362.522 |
| Approval dispatch → independent result observed | 17,742.680389 | 12,694.266119 | 528.928 |
| Full observer bracket | 92,702.285094 | 57,742.210514 | 2,405.925 |

83.6504% of observed aggregate saving lies before review. This interval includes input delivery, app selection, start grace, scanning, model/peer and local route execution, and observer polling. It does not isolate a causal provider time. Block ratios remain heterogeneous (see original archive).

## Conditional target budget on these exact 24 tasks
20× would require aggregate **4,635.114255 ms** (193.13 ms/task); 1000× would require **92.702285 ms** (3.8626 ms/task). If the candidate's **observed scripted** approval interval remains unchanged, even removing every other interval gives a mathematical maximum 10.654789× versus this exact baseline. If preserving only the original independent observer's 350 ms scripted review wait once per task, ceiling is 11.035986×. The latter is a property of the test script, not a human or physical-device bound; no change to approvals or observer timing is authorized. Do not equate different task classes, process-start, real provider or physical device timings. A new task architecture preserving explicit approval and an independent physical benchmark would be needed to make a 20×/1000× physical claim. No result or gate changed by this analysis.
