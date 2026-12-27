import unittest
from learned_routes.journal import Executed,Outcome
from adaptive_routes.session import AdaptiveSession
from adaptive_routes.storage import SegmentStore
from .common import PATH,NOW,frames,train,first_burst

class StopTests(unittest.TestCase):
    def test_stop_at_each_boundary_across_two_bursts(self):
        store=SegmentStore();self.addCleanup(store.close);train(store)
        for boundary in range(16):
            screens=frames();run=AdaptiveSession(store,screens[0],NOW+1);taps=[];tickets=[]
            def choose(stage):run.choose(tickets[-1],'s1',PATH[stage])
            def tap(*_):taps.append(1);return True
            events=[lambda:tickets.append(run.hints()),lambda:choose(0),lambda:run.executed(Executed.on(screens[0],PATH[0],True)),lambda:run.observed(screens[1]),
                    lambda:run.local(screens[1],tap),lambda:run.observed(screens[2]),lambda:run.local(screens[2],tap),lambda:run.observed(screens[3]),
                    lambda:tickets.append(run.hints()),lambda:choose(3),lambda:run.executed(Executed.on(screens[3],PATH[3],True)),lambda:run.observed(screens[4]),
                    lambda:run.local(screens[4],tap),lambda:run.observed(screens[5]),lambda:run.local(screens[5],tap),lambda:run.observed(screens[6])]
            for i,event in enumerate(events):
                if i==boundary:run.stop();count=len(taps)
                event()
            self.assertEqual(len(taps),count);self.assertFalse(run.finish(Outcome(run.token,7,True,(1,2,3,4,5,6)),NOW+1))

    def test_old_task_ticket_and_reentrant_receipt_rejected(self):
        s=SegmentStore();self.addCleanup(s.close);train(s);old=AdaptiveSession(s,frames()[0],NOW+1).hints()
        screens=frames();run=AdaptiveSession(s,screens[0],NOW+1);new=run.hints()
        self.assertFalse(run.choose(old,'s1',PATH[0]));self.assertIs(run.hints(),new)
        run,screens=first_burst(s)
        def actuator(permit):
            self.assertFalse(run.executed(Executed.on(screens[1],PATH[1],True)))
            self.assertIsNone(permit.take(screens[1]));return True
        self.assertFalse(run.dispatch(screens[1],actuator))
