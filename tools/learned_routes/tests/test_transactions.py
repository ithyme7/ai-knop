import tempfile
import unittest
from pathlib import Path
from learned_routes.journal import Executed,Outcome
from learned_routes.session import Session
from learned_routes.storage import Store
from learned_routes.scope import Scope
from .common import SCOPE,NOW,frames,route,train

class TransactionTests(unittest.TestCase):
    def test_insertion_failure_rolls_back_expiry_and_existing_rows(self):
        s=Store();self.addCleanup(s.close);self.assertTrue(train(s))
        before=s.db.execute('SELECT * FROM routes').fetchall()
        s.db.execute("CREATE TRIGGER broken BEFORE INSERT ON routes BEGIN SELECT RAISE(ABORT,'broken'); END")
        self.assertFalse(s.save(Scope(2,1,1),route(),NOW+7*86400,s.lease()))
        self.assertEqual(s.db.execute('SELECT * FROM routes').fetchall(),before)

    def test_concurrent_store_instances_cannot_repopulate_after_erase(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'r.db';one=Store(path);two=Store(path)
            try:
                self.assertTrue(train(one));lease=one.lease()
                self.assertTrue(two.invalidate())
                self.assertFalse(one.save(SCOPE,route(),NOW+1,lease))
                self.assertEqual(one.lookup(SCOPE,route().source,NOW+1,lease),())
            finally:two.close();one.close()

    def test_completed_task_replay_cannot_refresh_confirmation_time(self):
        s=Store();self.addCleanup(s.close);screens=frames();run=Session(s,screens[0],NOW)
        for i,current in enumerate(screens[:-1]):
            run.executed(Executed(current.tick,current.controls[0],True,current.generation));run.observed(screens[i+1])
        proof=Outcome(run.token,4,True,(1,2,3))
        self.assertTrue(run.finish(proof,NOW))
        self.assertFalse(run.finish(proof,NOW+10))
        self.assertEqual(s.db.execute('SELECT confirmed FROM routes').fetchone()[0],NOW)
