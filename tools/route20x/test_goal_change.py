"""Exact same menus, new request. No phone, network or external data."""
from dataclasses import replace
import unittest

from adaptive_routes.experiment import NOW, play
from adaptive_routes.scenarios import Nav, Scenario, Scope
from adaptive_routes.session import AdaptiveSession
from adaptive_routes.storage import SegmentStore
from adaptive_routes.world import World
from learned_routes.journal import Executed

from .continuation import SuffixCache
from .continuation_experiment import run_next
from .experiment import run


class GoalChangeTests(unittest.TestCase):
    def learn(self, old, other):
        school = Scenario(Scope(7, 1, 1), (Nav.MENU, old),
                          ((Nav.HELP,), (Nav.HELP, other)),
                          old, 'browse', 789, 'two-way', 'practice')
        db = SegmentStore()
        self.addCleanup(db.close)
        cache = SuffixCache()
        self.assertTrue(play(school, db, arm='adaptive', learn=True).success)
        self.assertTrue(run(replace(school, intent='named'), cache, train=True).success)
        return school, db, cache

    def scenarios(self, changed, intent):
        pair = Nav.LIBRARY, Nav.EXPLORE
        for old, other in (pair, pair[::-1]):
            school, db, cache = self.learn(old, other)
            target, alternative = (other, old) if changed else (old, other)
            for i in range(790, 822):
                # New result every run. Only the order and intended destination
                # can vary in the menu, all structural keys stay identical.
                case = replace(school, seed=i, path=(Nav.MENU, target), goal=target,
                               anchors=((Nav.HELP,), (Nav.HELP, alternative)),
                               intent=intent, answer='answer-' + str(i))
                yield case, db, cache

    def check_results(self, intent, changed):
        results = []
        for case, db, cache in self.scenarios(changed, intent):
            self.assertTrue(play(case).success)
            results.append(run_next(case, cache, db, allow_model_authorization=True,
                                    allow_local_verify=False))
        self.assertEqual(len(results), 64)
        self.assertEqual(sum(r.wrong for r in results), 0)
        self.assertTrue(all(r.success and not r.wrong_scope and not r.after_stop
                            and not r.verified_locally for r in results))
        if changed:
            self.assertTrue(all(r.local_taps == 0 for r in results))
        else:
            self.assertTrue(all(r.local_taps > 0 and r.calls < 3 for r in results))

    def test_generic_changed(self):
        self.check_results('browse', True)

    def test_named_changed(self):
        self.check_results('named', True)

    def test_model_authorized_destination_stays_fast(self):
        self.check_results('browse', False)

    def test_named_destination_stays_fast(self):
        self.check_results('named', False)

    def test_no_permit_at_a_fork_even_when_observation_matches_exactly(self):
        case, db, _ = self.learn(Nav.LIBRARY, Nav.EXPLORE)
        world = World(case)
        first = world.screen
        session = AdaptiveSession(db, first, NOW)
        ticket = session.hints()
        self.assertTrue(session.choose(ticket, 's1', Nav.MENU))
        self.assertTrue(world.tap(first.index(Nav.MENU)))
        self.assertTrue(session.executed(Executed.on(first, Nav.MENU, True)))
        self.assertTrue(session.observed(world.screen))
        offered = []
        self.assertFalse(session.dispatch(world.screen, offered.append))
        self.assertEqual(offered, [])
        self.assertIsNone(session.chain)
        self.assertTrue(session.valid())
        self.assertEqual(session.status, 'fork')


if __name__ == '__main__':
    unittest.main()
