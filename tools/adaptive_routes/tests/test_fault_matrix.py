"""Deterministic negative testing: injected faults cannot dispatch a local action."""
import random
import unittest
from dataclasses import replace
from learned_routes.scope import Scope
from learned_routes.vocabulary import Nav
from learned_routes.journal import Outcome
from adaptive_routes.storage import SegmentStore
from .common import PATH,NOW,train,first_burst

class FaultMatrix(unittest.TestCase):
    def test_256_preliminary_or_final_frame_faults_in_both_stages(self):
        rng=random.Random(27122027);s=SegmentStore();self.addCleanup(s.close);train(s)
        before=s.db.execute('SELECT * FROM segments ORDER BY app,source').fetchall()
        for case in range(256):
            run,screens=first_burst(s);stage=1+case%2
            if stage==2:self.assertTrue(run.local(screens[1],lambda *_:True));self.assertTrue(run.observed(screens[2]))
            frame=screens[stage];action=PATH[stage]
            changes=(dict(scope=Scope(2,1,1)),dict(scope=Scope(1,2,1)),dict(scope=Scope(1,1,2)),
                     dict(window=frame.window+1),dict(tick=frame.tick+1),dict(generation=object()),
                     dict(controls=(action,action)),dict(controls=(action,Nav.INFO)),dict(controls=(1,Nav.HELP)),
                     dict(evidence=True),dict(plain=False),dict(permitted=False),dict(pending_read=False))
            fresh=replace(frame,**rng.choice(changes));taps=[]
            if case%4<2:
                self.assertFalse(run.local(fresh,lambda *_:taps.append(1) or True))
            else:
                def actuator(p):
                    if p.take(fresh) is not None and not p.cancelled:taps.append(1);return True
                    return False
                self.assertFalse(run.dispatch(frame,actuator))
            self.assertEqual(taps,[]);self.assertIsNone(run.hints())
            self.assertFalse(run.finish(Outcome(run.token,7,True,(1,2,3,4,5,6)),NOW+1))
        self.assertEqual(s.db.execute('SELECT * FROM segments ORDER BY app,source').fetchall(),before)
