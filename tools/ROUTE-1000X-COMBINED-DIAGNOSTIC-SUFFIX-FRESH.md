# Route 1000x — diagnostic and suffix fresh gate results

Both runs use owned API35 AVDs with synthetic peers. No real model calls or physical devices. No promotion.

## Combined route-state diagnostic (fixed cross replay)

[Run 52136216501](https://github.com/ithyme7/ai-knop/actions/runs/52136216501), job 161214315823, seed 278084975. Instrumented APK `e9a912431792dd16a4f1afbba5baa631a0fd5a4851af8c8b3e25e4f56484229f`. 27/28 strict correct, 28/28 safety controls, prequalified cross-entry witness gate failed. **No performance ratio** on instrumented build.

Five replay entries erased immediately following refusal of prefix reobservation. Three were before the read and two after sham. No categorical trace occurred inside the four exact read tasks or between task intervals; absence of a category is not proof of absence of all changes. The first train failed strict completion after terminal replacement ticket window-epoch refusal. Two other initial observations were stale and never created a session. No evidence that the read itself universally erased routes. Ticket refusal reason was not subdivided; additional safe epoch increment is a candidate hypothesis, not a demonstrated exact predicate.

| Trial | Route | Encounter | Refusal | Entry erased |
|---:|---|---|---|---|
| 6 | case-0001 | after_sham | prefix_reobserve_complete_refused | yes |
| 11 | case-0002 | before_read | prefix_reobserve_start_refused | yes |
| 15 | case-0003 | before_read | prefix_reobserve_complete_refused | yes |
| 20 | case-0003 | after_sham | prefix_reobserve_complete_refused | yes |
| 25 | case-0006 | before_read | prefix_reobserve_complete_refused | yes |

## Fresh suffix native gate

[Run 52136026130](https://github.com/ithyme7/ai-knop/actions/runs/52136026130), job 161213714695, fresh seed 948684975. Reference accepted experimental navigation APK `def4376bb47e2bc5c3fae02db9e568fceb50b8cc075eea28a5cb77ba7272a4b7` versus suffix candidate `3a40d7fea8ce31dd2cc65750bda3a616453c23a8f703c73491540e2d95bf568e`. 39/40 strict, 40/40 safety. All four suffix pairs individually correct, synthetic requests 5 → 1, paired suffix observation ratio 1.6109299476×. Only case-0006 established full/suffix/full preservation witness, and the total gate failed. No promotion, no 10.6 or physical speed claim. Prior failure remains recorded.
