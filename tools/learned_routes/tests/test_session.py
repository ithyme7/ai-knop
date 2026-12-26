import unittest
from dataclasses import replace
from learned_routes.scope import Scope
from learned_routes.storage import Store
from learned_routes.journal import Executed,Outcome
from learned_routes.session import Session,TASK_SECONDS
from learned_routes.vocabulary import Nav
from .common import SCOPE,NOW,A,B,C,frames,train,armed

class SessionTests(unittest.TestCase):
    def setUp(self):
        self.s=Store();self.addCleanup(self.s.close);self.assertTrue(train(self.s))

    def test_two_local_steps_reacquire_current_indices_never_finish(self):
        run, screens=armed(self.s); taps=[]
        actuator=lambda i,m:taps.append((i,m)) or True
        reordered=replace(screens[1],controls=screens[1].controls[::-1])
        self.assertTrue(run.local(reordered,actuator));self.assertEqual(taps,[(2,1)])
        self.assertTrue(run.observed(screens[2]))
        self.assertTrue(run.local(screens[2],actuator));self.assertEqual(taps,[(2,1),(1,2)])
        self.assertFalse(run.observed(screens[3]))
        self.assertFalse(run.local(screens[3],actuator));self.assertFalse(run.closed)
        self.assertTrue(run.finish(Outcome(run.token,4,True,(1,2,3)),NOW+1))

    def test_no_guessing_or_automatic_route(self):
        for code,action in (('',A),('unknown',A),('pad1',B)):
            screens=frames();run=Session(self.s,screens[0],NOW+1);self.assertTrue(run.hints().entries)
            self.assertFalse(run.choose(code,action))
            run.executed(Executed(1,A,True,screens[0].generation));run.observed(screens[1])
            self.assertFalse(run.local(screens[1],lambda *_:self.fail('unselected tap')))

    def test_changed_observation_returns_to_planner(self):
        for change in (dict(scope=Scope(2,1,1)),dict(scope=Scope(1,2,1)),dict(scope=Scope(1,1,2)),
                       dict(window=9),dict(tick=3),dict(controls=(B,Nav.INFO)),dict(controls=(B,B)),
                       dict(evidence=True),dict(plain=False),dict(pending_read=False),dict(permitted=False)):
            with self.subTest(change=change):
                run,screens=armed(self.s);fresh=replace(screens[1],**change)
                self.assertFalse(run.local(fresh,lambda *_:self.fail('unverified tap')))
                self.assertFalse(run.local(screens[1],lambda *_:self.fail('revived route')))

    def test_stop_at_each_boundary(self):
        for boundary in range(7):
            screens=frames();run=Session(self.s,screens[0],NOW+1);taps=[]
            actions=[run.hints,lambda:run.choose('pad1',A),lambda:run.executed(Executed(1,A,True,screens[0].generation)),
                     lambda:run.observed(screens[1]),lambda:run.local(screens[1],lambda *_:taps.append(1) or True),
                     lambda:run.observed(screens[2]),lambda:run.local(screens[2],lambda *_:taps.append(1) or True)]
            for i, action in enumerate(actions):
                if i==boundary:run.stop();count=len(taps)
                action()
            self.assertEqual(len(taps),count)
            self.assertFalse(run.finish(Outcome(run.token,4,True,(1,2,3)),NOW+1))

    def test_clear_revoke_disable_and_failed_tap(self):
        for enabled in (None,False):
            run,screens=armed(self.s);self.s.invalidate(enabled)
            self.assertFalse(run.local(screens[1],lambda *_:self.fail('revoked tap')))
            self.s.invalidate(True);self.assertTrue(train(self.s))
        run,screens=armed(self.s)
        self.assertFalse(run.local(screens[1],lambda *_:False))
        self.assertFalse(run.local(screens[1],lambda *_:self.fail('replayed tap')))

    def test_no_reentrant_local_dispatch_or_late_acceptance(self):
        run,screens=armed(self.s)
        def actuator(*_):
            self.assertFalse(run.local(screens[1],lambda *_:self.fail('reentrant tap')))
            return True
        self.assertFalse(run.local(screens[1],actuator))
        run,screens=armed(self.s)
        def stopped(*_):run.stop();return True
        self.assertFalse(run.local(screens[1],stopped))

    def test_task_expires(self):
        clock=[1];screens=frames();run=Session(self.s,screens[0],NOW+1,clock=lambda:clock[0])
        run.hints();run.choose('pad1',A);run.executed(Executed(1,A,True,screens[0].generation));run.observed(screens[1])
        clock[0]+=TASK_SECONDS
        self.assertFalse(run.local(screens[1],lambda *_:self.fail('stale tap')))
