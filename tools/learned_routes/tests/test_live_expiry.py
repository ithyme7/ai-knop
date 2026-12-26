import unittest
from learned_routes.journal import Executed
from learned_routes.session import Session
from learned_routes.storage import Store,WEEK
from .common import NOW,A,frames,train,armed

class LiveExpiryTests(unittest.TestCase):
    def test_expiry_during_task_blocks_previously_offered_path(self):
        s=Store();self.addCleanup(s.close);self.assertTrue(train(s))
        screens=frames();clock=[100]
        run=Session(s,screens[0],NOW+WEEK-1,clock=lambda:clock[0])
        self.assertTrue(run.hints().entries);self.assertTrue(run.choose('pad1',A))
        run.executed(Executed(1,A,True,screens[0].generation));run.observed(screens[1])
        clock[0]+=1
        self.assertFalse(run.local(screens[1],lambda *_:self.fail('expired local tap')))

    def test_evicted_route_does_not_dispatch(self):
        s=Store();self.addCleanup(s.close);self.assertTrue(train(s))
        run,screens=armed(s)
        s.db.execute('DELETE FROM routes')
        self.assertFalse(run.local(screens[1],lambda *_:self.fail('evicted local tap')))
