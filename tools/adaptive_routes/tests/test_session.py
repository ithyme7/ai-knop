import unittest
from dataclasses import replace
from learned_routes.journal import Executed,Outcome
from learned_routes.scope import Scope
from learned_routes.storage import WEEK
from learned_routes.vocabulary import Nav
from adaptive_routes.session import AdaptiveSession
from adaptive_routes.storage import SegmentStore
from .common import SCOPE,NOW,PATH,frames,train,first_burst

class SessionTests(unittest.TestCase):
    def setUp(self):
        self.store=SegmentStore();self.addCleanup(self.store.close);self.assertTrue(train(self.store))

    def test_long_task_uses_two_independent_bursts_never_completes_itself(self):
        run,screens=first_burst(self.store);taps=[]
        actuator=lambda i,m:taps.append((i,m)) or True
        self.assertTrue(run.local(screens[1],actuator));self.assertTrue(run.observed(screens[2]))
        self.assertTrue(run.local(screens[2],actuator));self.assertFalse(run.observed(screens[3]));self.assertEqual(run.status,'exhausted')
        self.assertFalse(run.local(screens[3],lambda *_:self.fail('third speculative tap')))
        ticket=run.hints();self.assertTrue(ticket.offer.entries)
        self.assertTrue(run.choose(ticket,'s1',PATH[3]));self.assertTrue(run.executed(Executed.on(screens[3],PATH[3],True)))
        self.assertTrue(run.observed(screens[4]));self.assertTrue(run.local(screens[4],actuator));self.assertTrue(run.observed(screens[5]))
        self.assertTrue(run.local(screens[5],actuator));self.assertFalse(run.observed(screens[6]));self.assertEqual(len(taps),4)
        self.assertFalse(run.closed);self.assertIsNone(run.hints());self.assertFalse(run.local(screens[6],lambda *_:self.fail('post-outcome tap')))
        self.assertTrue(run.finish(Outcome(run.token,7,True,(1,2,3,4,5,6)),NOW+1))

    def test_short_path_never_forces_second_followup(self):
        screens=frames();run=AdaptiveSession(self.store,screens[0],NOW+1);ticket=run.hints()
        self.assertTrue(run.choose(ticket,'s1kort',PATH[0]));run.executed(Executed.on(screens[0],PATH[0],True));run.observed(screens[1]);self.assertTrue(run.local(screens[1],lambda *_:True));self.assertFalse(run.observed(screens[2]))
        self.assertFalse(run.local(screens[2],lambda *_:self.fail('short route was expanded')))
        self.assertTrue(run.hints().offer.entries)

    def test_stale_ticket_cannot_arm_or_destroy_newer_ticket(self):
        screens=frames();run=AdaptiveSession(self.store,screens[0],NOW+1);old=run.hints();self.assertFalse(run.choose(old,'',PATH[0]));self.assertIsNone(run.hints())
        run.executed(Executed.on(screens[0],PATH[0],True));run.observed(screens[1]);new=run.hints();self.assertIsNot(old,new)
        self.assertFalse(run.choose(old,'s1',PATH[1]));self.assertIs(run.hints(),new);self.assertTrue(run.choose(new,'s1',PATH[1]))
        self.assertFalse(run.choose(old,'s1',PATH[1]));self.assertIsNotNone(run.chain)

    def test_changed_middle_falls_back_then_reuses_witnessed_suffix(self):
        newpath=(PATH[0],Nav.OVERVIEW,*PATH[2:]);screens=frames(newpath);run=AdaptiveSession(self.store,screens[0],NOW+1)
        t=run.hints();self.assertTrue(run.choose(t,'s1',newpath[0]));run.executed(Executed.on(screens[0],newpath[0],True));self.assertFalse(run.observed(screens[1]));self.assertEqual(run.status,'mismatch')
        t=run.hints();self.assertFalse(t.offer.entries);run.choose(t,'',newpath[1]);run.executed(Executed.on(screens[1],newpath[1],True));run.observed(screens[2]);t=run.hints()
        self.assertTrue(t.offer.entries);self.assertTrue(run.choose(t,'s1',newpath[2]))

    def test_freshness_guards_and_reacquire_reordered_indices(self):
        for change in (dict(generation=object()),dict(scope=Scope(1,2,1)),dict(window=5),dict(tick=3),
                       dict(controls=(PATH[1],Nav.INFO)),dict(evidence=True),dict(permitted=False),dict(pending_read=False)):
            run,screens=first_burst(self.store);self.assertFalse(run.local(replace(screens[1],**change),lambda *_:self.fail('unsafe local tap')));self.assertIsNone(run.hints())
        run,screens=first_burst(self.store);indices=[]
        self.assertTrue(run.local(replace(screens[1],controls=screens[1].controls[::-1]),lambda a,b:indices.append((a,b)) or True));self.assertEqual(indices,[(2,1)])

    def test_clear_expiry_eviction_and_recovery(self):
        for kind in ('clear','evict','replan'):
            run,screens=first_burst(self.store)
            if kind=='clear':self.store.invalidate()
            elif kind=='evict':self.store.db.execute('DELETE FROM segments')
            else:run.replan()
            self.assertFalse(run.local(screens[1],lambda *_:self.fail('revoked route')));train(self.store)
        screens=frames();clock=[1];run=AdaptiveSession(self.store,screens[0],NOW+WEEK-1,clock=lambda:clock[0]);t=run.hints();run.choose(t,'s1',PATH[0]);run.executed(Executed.on(screens[0],PATH[0],True));run.observed(screens[1]);clock[0]+=1
        self.assertFalse(run.local(screens[1],lambda *_:self.fail('expired route')))
