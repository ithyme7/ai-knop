import threading
import unittest
from dataclasses import replace
from learned_routes.scope import Scope
from learned_routes.journal import Executed
from adaptive_routes.storage import SegmentStore
from .common import PATH,NOW,frames,train,first_burst

class DispatchTests(unittest.TestCase):
    def setUp(self):self.s=SegmentStore();self.addCleanup(self.s.close);train(self.s)

    def test_reacquire_on_final_scan_and_permit_single_use(self):
        run,screens=first_burst(self.s);seen=[];permits=[]
        def actuator(permit):
            permits.append(permit);actual=replace(screens[1],controls=screens[1].controls[::-1])
            seen.append(permit.take(actual));self.assertIsNone(permit.take(actual));return True
        self.assertTrue(run.dispatch(screens[1],actuator));self.assertEqual(seen,[(2,1)])
        self.assertTrue(permits[0].cancelled);self.assertIsNone(permits[0].take(screens[1]))
        self.assertTrue(run.observed(screens[2]))

    def test_actuator_claim_without_consuming_permit_rejected(self):
        run,screens=first_burst(self.s);self.assertFalse(run.dispatch(screens[1],lambda _:True));self.assertIsNone(run.hints())

    def test_final_scan_cross_scope_and_controls_rejected(self):
        for change in (dict(scope=Scope(1,2,1)),dict(window=1),dict(generation=object()),dict(evidence=True),dict(permitted=False)):
            run,screens=first_burst(self.s)
            def actuator(p):self.assertIsNone(p.take(replace(screens[1],**change)));return True
            self.assertFalse(run.dispatch(screens[1],actuator))

    def test_erase_between_preliminary_and_final_scan(self):
        run,screens=first_burst(self.s)
        def actuator(p):self.s.invalidate();self.assertIsNone(p.take(screens[1]));return True
        self.assertFalse(run.dispatch(screens[1],actuator))

    def test_stop_visible_before_final_scan_even_if_lock_is_held(self):
        run,screens=first_burst(self.s);entered=threading.Event();resume=threading.Event();result=[];taps=[]
        def actuator(p):
            entered.set();resume.wait(2)
            indexes=p.take(screens[1])
            if indexes is None or p.cancelled:return False
            taps.append(indexes);return True
        worker=threading.Thread(target=lambda:result.append(run.dispatch(screens[1],actuator)))
        stopper=threading.Thread(target=run.stop);worker.start()
        try:
            self.assertTrue(entered.wait(2));stopper.start();self.assertTrue(run.cancelled.wait(2))
        finally:resume.set();worker.join(2);stopper.join(2)
        self.assertEqual(taps,[]);self.assertEqual(result,[False])

    def test_cross_thread_permit_cannot_consume_or_deadlock(self):
        run,screens=first_burst(self.s);attempts=[]
        def actuator(p):
            child=threading.Thread(target=lambda:attempts.append(p.take(screens[1])))
            child.start();child.join(1);self.assertFalse(child.is_alive());self.assertEqual(attempts,[None])
            return p.take(screens[1]) is not None and not p.cancelled
        self.assertTrue(run.dispatch(screens[1],actuator))

    def test_revocation_after_take_is_visible_at_physical_gate(self):
        run,screens=first_burst(self.s);taps=[]
        def actuator(p):
            self.assertIsNotNone(p.take(screens[1]));self.s.invalidate()
            if not p.cancelled:taps.append(1)
            return bool(taps)
        self.assertFalse(run.dispatch(screens[1],actuator));self.assertEqual(taps,[])

    def test_receipt_field_cannot_be_filled_without_take(self):
        run,screens=first_burst(self.s)
        def actuator(p):
            with self.assertRaises(AttributeError):p.frame=screens[1]
            return True
        self.assertFalse(run.dispatch(screens[1],actuator))
