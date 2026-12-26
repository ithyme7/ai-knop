import threading
import unittest
from dataclasses import replace
from learned_routes.journal import Executed,Outcome
from learned_routes.session import Session
from learned_routes.storage import Store
from learned_routes.vocabulary import Nav
from .common import NOW,A,B,C,frames,train,armed

class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.store=Store();self.addCleanup(self.store.close);self.assertTrue(train(self.store))

    def test_old_task_receipt_with_reused_window_and_tick(self):
        one,two=frames(),frames()
        run=Session(self.store,two[0],NOW+1)
        run.hints();run.choose('pad1',A)
        self.assertFalse(run.executed(Executed(1,A,True,one[0].generation)))
        self.assertFalse(run.observed(two[1]))
        self.assertFalse(run.local(two[1],lambda *_:self.fail('replayed old task')))

    def test_old_task_observation_with_same_scope_and_shape(self):
        run,screens=armed(self.store)
        prior=frames()[1]
        self.assertEqual(prior.shape,screens[1].shape)
        self.assertFalse(run.local(prior,lambda *_:self.fail('stale task')))
        self.assertFalse(run.local(screens[1],lambda *_:self.fail('revived route')))

    def test_delayed_frame_rejects_later_receipt(self):
        run,screens=armed(self.store)
        self.assertTrue(run.local(screens[1],lambda *_:True))
        self.assertFalse(run.observed(screens[1]))
        self.assertFalse(run.observed(screens[2]))
        self.assertFalse(run.local(screens[2],lambda *_:self.fail('delayed frame')))

    def test_stop_flag_visible_to_inflight_actuator(self):
        run,screens=armed(self.store);entered=threading.Event();allow=threading.Event();taps=[];results=[]
        def actuator(*_):
            entered.set();self.assertTrue(allow.wait(2))
            if run.cancelled.is_set():return False
            taps.append(1);return True
        worker=threading.Thread(target=lambda:results.append(run.local(screens[1],actuator)))
        stopper=threading.Thread(target=run.stop)
        worker.start()
        try:
            self.assertTrue(entered.wait(2));stopper.start()
            self.assertTrue(run.cancelled.wait(2));allow.set()
        finally:
            allow.set();worker.join(2)
            if stopper.ident is not None:stopper.join(2)
        self.assertEqual(taps,[]);self.assertEqual(results,[False]);self.assertFalse(worker.is_alive())

    def test_explicit_alternatives_pruned_at_first_observation(self):
        self.assertTrue(train(self.store,frames(branch=Nav.OVERVIEW)))
        for branch in (B,Nav.OVERVIEW):
            screens=frames(branch=branch);run=Session(self.store,screens[0],NOW+1)
            self.assertEqual(run.hints().combination(),'pad1+pad2')
            self.assertTrue(run.choose('pad1+pad2',A))
            self.assertTrue(run.executed(Executed(1,A,True,screens[0].generation)))
            self.assertTrue(run.observed(screens[1]));self.assertEqual(run.alternatives,())
            self.assertIs(run.route.second,branch)
            self.assertTrue(run.local(screens[1],lambda *_:True))
            self.assertTrue(run.observed(screens[2]))
            self.assertTrue(run.local(screens[2],lambda *_:True))

    def test_replan_abandons_route_and_learning_without_stopping_external_planner(self):
        run,screens=armed(self.store)
        run.replan()
        self.assertFalse(run.stopped)
        self.assertFalse(run.hints().entries)
        self.assertFalse(run.local(screens[1],lambda *_:self.fail('recovery tap')))
        self.assertFalse(run.finish(Outcome(run.token,4,True,(1,2,3)),NOW+1))
