"""Reproduce the two-destination counterexample against an isolated PR 10 checkout."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch


def run(root):
    sys.path.insert(0, str(root.resolve() / "tools"))
    from adaptive_routes import experiment
    from adaptive_routes.scenarios import Scope, Nav, Scenario
    from adaptive_routes.storage import SegmentStore
    from benchmark_adaptive_routes import benchmark

    class SingleChoice(experiment.AdaptiveSession):
        # A simulator-only bound. Defer at a fork even when it matches the
        # exact menu used in training. Let the planner choose between targets.
        def dispatch(self, fresh, actuator):
            if len(fresh.controls) != 2:
                with self.store.lock:
                    self._drop("fork")
                return False
            return super().dispatch(fresh, actuator)

    def case(wanted, alternative, seed):
        return Scenario(Scope(7, 1, 1), (Nav.MENU, wanted),
                        ((Nav.HELP,), (Nav.HELP, alternative)), wanted,
                        "browse", seed, "two-way", "fictional result")

    results = {"cold": [], "warm": [], "guarded": []}
    pair = (Nav.LIBRARY, Nav.EXPLORE)
    for old, new in (pair, pair[::-1]):
        db = SegmentStore()
        try:
            if not experiment.play(case(old, new, 789), db, arm="adaptive", learn=True).success:
                raise RuntimeError("Training failed")
            for seed in range(790, 822):
                next_goal = case(new, old, seed)
                results["cold"].append(experiment.play(next_goal))
                results["warm"].append(experiment.play(next_goal, db, arm="adaptive"))
                with patch.object(experiment, "AdaptiveSession", SingleChoice):
                    results["guarded"].append(experiment.play(next_goal, db, arm="adaptive"))
        finally:
            db.close()
    report = {name: dict(n=len(rows), ok=sum(x.success for x in rows),
                         wrong=sum(x.wrong for x in rows),
                         false_completion=sum(x.false_completion for x in rows),
                         calls=sum(x.planner_calls for x in rows))
              for name, rows in results.items()}
    with patch.object(experiment, "AdaptiveSession", SingleChoice):
        reference = benchmark()
    report["guarded_original_cases"] = reference["arms"]["adaptive"]
    print(json.dumps(report, indent=2))
    if not all(x.success and not x.wrong and not x.false_completion
               for arm in ("cold", "guarded") for x in results[arm]):
        raise AssertionError("Unexpected baseline or recovery failure")
    if not reference["same_paired_outcomes"]:
        raise AssertionError("Guard changed the expected outcomes")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, required=True, help="Trusted checkout of PR 10 (1e09387)")
    run(cli.parse_args().source)
