# A different destination in the same menu

This branch is based on [PR 11 at 5a41a1c](https://github.com/ithyme7/ai-knop/commit/5a41a1c07d96d7f37913dcb7ed0d7c81fc86fd24). It changes the Python experiment only. Existing handset software, the Java prototype, and the PR branch are unchanged.

## Reproduction

Train on Menu → Bibliotheek. Keep the same second menu with Bibliotheek, Verkennen and Help. Request Verkennen on a new run. Reverse the destinations and shuffle the controls for 32 seeds per direction. Each run has fresh result text. These are variants of one counterexample.

The generic fallback could select the old route based on its first step and treat an identical second menu as sufficient evidence for another click. The fix discards that segment before issuing a permit whenever the observed menu contains more than the action and its landmark. The planner can immediately use the current observation. The separate replay path for an explicitly authorized destination stays available.

| Simulated request | Successful before | Successful after |
| --- | ---: | ---: |
| Changed destination, generic | 0/64 | 64/64 |
| Changed destination, explicit | 64/64 | 64/64 |
| Unchanged destination, generic with authorization | 64/64 | 64/64 |
| Unchanged destination, explicit | 64/64 | 64/64 |

The simulator still requires the planner to verify each final answer. A rejected wrong attempt counts as a failure even if the simulator can subsequently choose correctly.

## Cost on the original fixtures

On 368 mixed cases the candidate used 1,056 simulated planner requests, up from 1,040 at the parent commit. On the explicit variant it used 916, up from 908. All paired outcomes were unchanged, with 304 successes and 64 expected blocks per set. No wrong attempts, scope errors or post-STOP actions were recorded in these two sets. The extra check can defer a menu with multiple harmless landmarks. The baseline uses the same fallback, so its counts also change. Compare the candidate at both commits directly.

The 35 original Python tests, 5 additional regression tests, 96 earlier route tests and 21 Java tests passed in Termux. These results cover simulated menus and a local JVM. They do not measure app completion time on Android.

```sh
sh tools/route20x/java/run.sh
cd tools
python -m unittest route20x.test_goal_change
python -m unittest discover -s route20x -t .
python -m unittest discover -s adaptive_routes -t .
python -m unittest discover -s learned_routes -t .
python -m route20x.continuation_experiment
```
