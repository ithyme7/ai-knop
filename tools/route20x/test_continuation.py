import unittest
from dataclasses import replace
from adaptive_routes.experiment import play
from adaptive_routes.scenarios import training, held_out
from adaptive_routes.storage import SegmentStore
from adaptive_routes.world import World
from learned_routes.journal import Executed
from learned_routes.vocabulary import Nav
from .continuation import ReadTask, SuffixCache
from .continuation_experiment import run_next
from .experiment import run
from .replay import Intent, TTL, TASK_TTL


class ContinuationTests(unittest.TestCase):
    def setUp(self):
        self.now=100
        self.cache=SuffixCache(lambda:self.now)
        self.case=replace(training()[0],intent='named')
        self.assertTrue(run(self.case,self.cache,train=True).success)
        self.world=World(self.case)
        self.intent=Intent(self.world.screen.scope,self.case.goal)

    def task(self,named=False,read_only=True):
        return ReadTask(self.cache,self.world.screen,lambda:self.world.stopped,
                        read_only=read_only,named=self.intent if named else None)

    def step(self,task):
        before=self.world.screen
        action=next(a for a in before.controls if a not in (Nav.HELP,Nav.INFO,Nav.INFORMATION))
        self.assertTrue(self.world.tap(before.index(action)))
        return task.observe(Executed.on(before,action,True),self.world.screen)

    def test_exact_suffix_without_relearning(self):
        task=self.task(named=True)
        self.assertTrue(self.step(task))
        routes=self.cache.lookup(self.intent,self.world.screen)
        self.assertEqual(len(routes[0].steps),len(self.case.path)-1)
        self.assertEqual(len(self.cache.entries),1)
        replay=task.arm()
        self.assertIsNotNone(replay)
        self.assertEqual(replay.advance(self.world.screen,self.world.tap,lambda:self.world.screen),'local')

    def test_requires_read_only_and_named_or_model_selected(self):
        self.assertIsNone(self.task(read_only=False).issue())
        self.assertIsNone(self.task(read_only=False,named=True).arm())
        self.assertIsNone(self.task().arm())
        self.assertIsNotNone(self.task(named=True).arm())

    def test_model_ticket_one_use_and_first_action_match(self):
        task=self.task()
        ticket=task.issue()
        self.assertIsNotNone(ticket)
        offer=ticket.offers[0]
        self.assertFalse(task.authorize(ticket,offer.code,offer.target,Nav.HELP))
        self.assertFalse(task.authorize(ticket,offer.code,offer.target,offer.first))
        self.assertIsNone(task.arm())

    def test_explicit_authorization(self):
        task=self.task()
        ticket=task.issue()
        offer=ticket.offers[0]
        self.assertTrue(task.authorize(ticket,offer.code,offer.target,offer.first))
        self.assertFalse(task.authorize(ticket,offer.code,offer.target,offer.first))
        self.assertIsNotNone(task.arm())

    def test_stale_ticket_after_accepted_transition(self):
        task=self.task()
        ticket=task.issue()
        offer=ticket.offers[0]
        self.assertTrue(self.step(task))
        self.assertFalse(task.authorize(ticket,offer.code,offer.target,offer.first))

    def test_window_scope_and_duplicate_receipts_close_task(self):
        task=self.task(named=True)
        before=self.world.screen
        action=self.case.path[0]
        self.world.tap(before.index(action))
        receipt=Executed.on(before,action,True)
        changed=replace(self.world.screen,window=self.world.screen.window+1)
        self.assertFalse(task.observe(receipt,changed))
        self.assertIsNone(task.arm())
        self.assertFalse(task.observe(receipt,self.world.screen))

    def test_epoch_expiry_and_stop_revoke_live_offer(self):
        for defect in ('epoch','expiry','stop'):
            self.setUp()
            task=self.task()
            t=task.issue()
            o=t.offers[0]
            if defect=='epoch':self.cache.invalidate()
            elif defect=='expiry':self.now+=TASK_TTL
            else:self.world.stopped=True
            self.assertFalse(task.authorize(t,o.code,o.target,o.first),defect)

    def test_original_task_deadline_applies_to_reentry(self):
        task=self.task(named=True)
        self.now+=TASK_TTL-1
        self.assertTrue(self.step(task))
        replay=task.arm()
        self.assertIsNotNone(replay)
        self.now+=1
        self.assertEqual(replay.advance(self.world.screen,self.world.tap,lambda:self.world.screen),'fallback')

    def test_suffix_expiry(self):
        self.now+=TTL
        self.assertFalse(self.cache.lookup(self.intent,self.world.screen))
        self.assertFalse(self.cache.targets(self.world.screen))

    def test_no_reentry_same_tick(self):
        task=self.task(named=True)
        self.assertIsNotNone(task.arm())
        self.assertIsNone(task.arm())

    def test_paired_model_authorization_and_no_oracle(self):
        store=SegmentStore()
        try:
            for c in training():
                run(replace(c,intent='named'),self.cache,train=True)
                play(c,store,arm='adaptive',learn=True)
            cases=held_out(repeats=4)
            baseline=[run(c,adaptive_store=store) for c in cases]
            candidate=[run_next(c,self.cache,store,allow_model_authorization=True) for c in cases]
            conservative=[run_next(c,self.cache,store,allow_model_authorization=True,allow_local_verify=False) for c in cases]
            self.assertEqual([r.success for r in baseline],[r.success for r in candidate])
            self.assertEqual([r.success for r in baseline],[r.success for r in conservative])
            self.assertLess(sum(r.calls for r in candidate),sum(r.calls for r in baseline))
            self.assertLess(sum(r.calls for r in conservative),sum(r.calls for r in baseline))
            self.assertTrue(all(not r.verified_locally for r in conservative))
            self.assertTrue(all(r.wrong==r.wrong_scope==r.after_stop==0 for r in candidate+conservative))
        finally:
            store.close()


if __name__=='__main__':
    unittest.main()
