# Native catalogue overlap: no end-to-end promotion

[Hosted run 52063271902](https://github.com/ithyme7/ai-knop/actions/runs/52063271902) completed successfully, all 12 recorded safety/task controls. Eight clean reads returned independent exact results with zero synthetic planner/decision requests; two private-content refusals and two real STOP controls passed. All four candidate clean tasks enqueued the same catalogue before the initial VERIFY layout and received the callback after it; all four controls enqueued after layout. Actual worker/layout overlap was 4.742–15.122 ms in the candidate clean tasks. The combined submit-to-catalogue-callback interval was 695.653/590.099 ms (sequential/overlap), but the total clean task times were 4938.834/5106.672 ms: **3.40% slower overall**. Three of four candidate task pairs were slower. Do not promote as a speed optimization. Keep default off and out of the combined candidate. Raw measurements: [native-catalog-overlap-first.json](route20x/results/native-catalog-overlap-first.json).

Neither experimental lane equals unmodified 10.6. No actual model call or physical device. No certified speed ratio.

## Already-visible destination

[Run 52063271869](https://github.com/ithyme7/ai-knop/actions/runs/52063271869) failed again during scanner service startup. The ready marker was absent, enabled service setting was null at timeout and recent tag-filtered log was empty. No native heading proof ran; root cause remains unknown. Rather than relaxing the startup guard, use a distinct proven task-service harness for future validation. The feature remains off and excluded from combined candidate. [Second startup record](route20x/results/native-destination-second.json).
