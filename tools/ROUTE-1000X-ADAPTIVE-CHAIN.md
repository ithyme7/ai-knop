# Adaptive long-to-short, one-way downgrade (isolated experiment)

This follows the rejected fixed-horizon six-step experiment in
`ROUTE-1000X-LONG-CHAIN.md`. The two patches are layered only on disposable
source copies of Android/Termux 10.6
`d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3`. They do not change the
installed phone, production files, other branches or persistent route state.

## Change and safety boundary

A long speculative suffix is canceled on *any* miss as before. The
current actual observation always goes to the ordinary model. There is
never an alternative local action using the canceled suffix, nor a retry of
an action with an ambiguous or missing receipt. The only change to what
happens *after* a miss is an irrevocable, in-task downgrade to the original
two-step forecasting limit in these strictly bounded circumstances:

- The shared 10.6 transition checks still pass: same task/app/window and
  expected tick, actual confirmed previous navigation, fresh menu shape,
  no content/evidence or unresolved user constraints, no progress failure,
  pending typed single-app read/open goal, and unique current rows.
- A long-only structural miss has at least one current passive landmark
  and would have passed the original short target/marker guards; or the
  old marker is absent precisely after an even nonzero number of confirmed
  local steps corresponding to a natural two-step boundary, the target
  remains unique and unvisited, and a different passive landmark is unique.
- The complete actual current observation reaches the model and the model
  makes a new normally validated action choice. Any new proposal is
  independently limited to two steps when staged. A second miss disables all
  verified chains in that task, exactly like the 10.6 short-chain policy.
- Missing/ambiguous targets, duplicate rows, repeated menu shapes, unknown
  content, missing receipts, window changes, result evidence and any other
  failed baseline guard cannot use the downgrade. STOP, current indices,
  final Android revalidation and result verification are unchanged.
- The downgrade and hard-disable latches survive model transport reconnects;
  the old suffix does not. A new task has neither the previous suffix nor
  these latches. No app or user-specific identity is persisted.

Long local continuation now also rejects **any additional structural
destination** other than the predicted action, anchor or existing harmless
chrome, and rejects duplicate labels even in chrome. An extra navigation
button is not evidence that the forecast is the desired route. For example,
after a wrong long forecast has proposed a plausible different menu entry,
both the predicted and correct destinations may be visible together. The
new long guard abstains on that screen and the ordinary model sees the
actual choices. This is deliberately conservative, not a proof of semantic
correctness: a bad prediction can still coincide with the only visible
structural destination.

## Reproduce the three-arm comparison

```sh
python3 tools/route20x/termux/compare_adaptive_chain.py /path/to/ai-knop-checkout > paired.json
```

This runner verifies the pinned baseline hashes and the exact intermediate
patch hashes; applies no patch outside temporary directories; tests all
three arms using the original 22-case suite; tests the intermediate with
its 15 new cases and the adaptive arm with 26 cases; then independently
runs each arm on the 48 existing synthetic cases, 434 position-varied stress
cases and 10 original frozen repository fixtures. The existing fixtures
and their separate oracle are run without `--live`. The new stress cases are
designed navigational counterexamples, not samples from actual Android use.
All results, including intermediate failures, are emitted in the report.
The runner refuses to treat request counts from incorrectly completed arms
as comparable efficiency gains.

## Observed results

| Group | 10.6 correct / requests | Fixed six correct / attempts | Adaptive correct / requests | Adaptive request reduction |
|---|---:|---:|---:|---:|
| Stable menus (28) | 28 / 92 | 28 / 64 | 28 / 64 | 30.43% |
| Original change controls (20) | 20 / 85 | 20 / 124 | 20 / 85 | 0% |
| Prior combined (48) | 48 / 177 | 48 / 188 | 48 / 149 | 15.82% |
| Position-varied stress (434) | 434 / 2814 | **410 / 2694** | 434 / 2570 | 8.67% |
| Frozen repository fixtures (10) | 10 / 30 | 10 / 30 | 10 / 30 | 0% |

The 434-case matrix covers marker change, future/previous destination
appearing, unrelated extra destination, duplicate marker, unknown rows,
window change, stale receipt and deliberately wrong extra-horizon proposals
at varying route depths/positions. The intermediate arm fails all 24 of
the deliberately wrong extra-horizon counterexamples by selecting a
plausible wrong visible entry. Its 2,694 is an attempted-request count
including tasks stopped at their first failed action, **not comparable to
a complete successful arm**. The adaptive arm completes all 24 correctly
with 98 scripted requests vs baseline 112.

The adaptive arm still uses more requests in 4 of the original 48 cases
and 64 of the 434 stress cases. Four original control regressions are
offset by savings elsewhere. The original 10 repository cases do not
improve at all. The new guards and prompts may also create computation
or real-model token overhead not measured here.

Original 22-case suites passed on all three arms, 15 intermediate and 26
adaptive tests passed, and all 57 frozen portable suites passed on the
adaptive candidate (host executable shim for shell fixtures). The
matrix asserts exact current action/index and final fixture answer, and
requires a real planner round *in the scripted system* at all hard fault
observations. The dedicated tests check permanent downgrade, oversized
uninvited new proposal, second miss, missing target and alternate marker,
duplicate chrome, repeated scene, evidence, STOP and reconnect.

**Decision:** keep candidate experimental. No actual model calls, physical
Android tests, model timing, token costs, independent field correctness,
privacy or STOP latency measurements were made in this comparison. None of
these counts establishes a 20× or a 1,000× end-to-end speedup. Test a
representative fixed device workload using the existing independent
measurement protocol before enabling any new policy.
