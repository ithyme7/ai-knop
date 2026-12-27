import unittest
from dataclasses import replace
from adaptive_routes.journal import Ledger
from adaptive_routes.derive import MAX_TASK_ACTIONS
from learned_routes.journal import Executed,Outcome
from learned_routes.scope import Scope
from learned_routes.vocabulary import Nav
from .common import PATH,frames,segments

class LedgerTests(unittest.TestCase):
    def completed(self,path=PATH):
        screens=frames(path);token=object();ledger=Ledger(screens[0],token)
        for i,s in enumerate(screens[:-1]):
            self.assertTrue(ledger.executed(Executed.on(s,path[i],True)))
            self.assertTrue(ledger.observe(screens[i+1]))
        return ledger,Outcome(token,len(path)+1,True,tuple(range(1,len(path)+1)))

    def test_short_and_long_complete_task(self):
        for length in (2,3,5,6):
            ledger,proof=self.completed(PATH[:length])
            self.assertEqual(ledger.finish(proof),segments(PATH[:length]))
            self.assertEqual(ledger.finish(proof),())

    def test_no_partial_or_unrelated_proof(self):
        for change in (dict(success=False),dict(task=object()),dict(tick=99),dict(contributing_ticks=(1,2)),
                       dict(contributing_ticks=(True,2,3,4,5,6))):
            ledger,proof=self.completed();self.assertEqual(ledger.finish(replace(proof,**change)),())
        screens=frames();token=object();ledger=Ledger(screens[0],token)
        ledger.executed(Executed.on(screens[0],PATH[0],True));ledger.observe(screens[1])
        self.assertEqual(ledger.finish(Outcome(token,2,True,(1,))),())

    def test_replayed_delayed_wrong_scope_receipts_fail(self):
        screens=frames();receipt=Executed.on(screens[0],PATH[0],True)
        for bad in (replace(receipt,tick=2),replace(receipt,generation=object()),replace(receipt,scope=Scope(2,1,1)),
                    replace(receipt,window=92),replace(receipt,source=screens[1].shape),replace(receipt,accepted=False)):
            ledger=Ledger(screens[0],object());self.assertFalse(ledger.executed(bad));self.assertFalse(ledger.observe(screens[1]))

    def test_recovery_loop_and_extra_action_after_evidence(self):
        s=frames();l=Ledger(s[0],object());l.executed(Executed.on(s[0],PATH[0],True));l.observe(s[1]);l.executed(Executed.on(s[1],PATH[1],True))
        self.assertFalse(l.observe(replace(s[0],tick=3)))
        l,proof=self.completed(PATH[:2]);self.assertFalse(l.executed(Executed.on(l.current,PATH[2],True)))
        self.assertEqual(l.finish(proof),())
