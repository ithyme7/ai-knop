import unittest
from dataclasses import replace
from adaptive_routes.scenarios import training, held_out
from adaptive_routes.world import World
from adaptive_routes.storage import SegmentStore
from adaptive_routes.experiment import play
from learned_routes.scope import Scope
from learned_routes.vocabulary import Nav
from learned_routes.journal import Outcome
from .experiment import run, paired
from .replay import Cache, Intent, Recorder, Replay, Witness, Step, TTL, TASK_TTL


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.now=100
        self.cache=Cache(lambda:self.now)
        self.case=replace(training()[0],intent='named')
        self.assertTrue(run(self.case,self.cache,train=True).success)
        self.world=World(self.case)
        self.intent=Intent(self.world.screen.scope,self.case.goal)

    def replay(self):
        return Replay(self.cache,self.intent,self.world.screen,lambda:self.world.stopped)

    def advance(self, replay):
        return replay.advance(self.world.screen,self.world.tap,lambda:self.world.screen)

    def test_exact_intent_model_free(self):
        result=run(self.case,self.cache)
        self.assertTrue(result.success)
        self.assertEqual(result.calls,0)
        self.assertTrue(result.verified_locally)

    def test_browse_or_other_goal_not_authorized(self):
        self.assertGreater(run(replace(self.case,intent='browse'),self.cache).calls,0)
        self.assertFalse(self.cache.lookup(Intent(self.intent.scope,Nav.INFO),self.world.screen))

    def test_scope_and_version_isolation(self):
        for scope in (Scope(99,1,1),Scope(1,2,1),Scope(1,1,2)):
            replay=Replay(self.cache,Intent(scope,self.case.goal),self.world.screen,lambda:False)
            self.assertEqual(self.advance(replay),'fallback')
        self.assertEqual(self.world.position,0)

    def test_stop_at_every_boundary(self):
        for i in range(len(self.case.path)):
            self.world=World(self.case)
            replay=self.replay()
            for _ in range(i):
                self.assertEqual(self.advance(replay),'local')
            self.world.stopped=True
            self.assertEqual(self.advance(replay),'fallback')
            self.assertEqual(self.world.position,i)
            self.assertEqual(self.world.after_stop,0)

    def test_clear_revokes_pending_replay_and_training(self):
        replay=self.replay()
        witness=self.cache.lookup(self.intent,self.world.screen)[0]
        epoch=self.cache.epoch
        self.cache.invalidate()
        self.assertFalse(self.cache.save(witness,epoch))
        self.assertEqual(self.advance(replay),'fallback')
        self.assertEqual(self.world.position,0)

    def test_expiry_and_task_timeout(self):
        replay=self.replay()
        self.now+=TASK_TTL
        self.assertEqual(self.advance(replay),'fallback')
        self.now+=TTL
        self.assertFalse(self.cache.lookup(self.intent,self.world.screen))

    def test_changed_or_untrusted_frame(self):
        for frame in (replace(self.world.screen,permitted=False),
                      replace(self.world.screen,window=43),
                      replace(self.world.screen,generation=object()),
                      replace(self.world.screen,tick=5),
                      replace(self.world.screen,controls=(Nav.MENU,Nav.MENU,Nav.HELP)),
                      replace(self.world.screen,evidence=True)):
            replay=self.replay()
            self.assertEqual(replay.advance(frame,self.world.tap,lambda:self.world.screen),'fallback')
        self.assertEqual(self.world.position,0)

    def test_ambiguous_first_step_falls_back(self):
        witness=self.cache.lookup(self.intent,self.world.screen)[0]
        first=witness.steps[0]
        conflicting=Step(first.shape,first.marker,first.action)
        alternative=Witness(self.intent,(conflicting,*witness.steps[1:]))
        self.assertTrue(self.cache.save(alternative,self.cache.epoch))
        self.assertEqual(self.advance(self.replay()),'fallback')
        self.assertEqual(self.world.position,0)

    def test_proof_cannot_be_forged_by_other_task(self):
        recorder=Recorder(self.intent,self.world.screen)
        self.assertIsNone(recorder.finish(Outcome(object(),1,True,())))

    def test_variants_pruned_by_observed_shape(self):
        for exercise in training():
            run(replace(exercise,intent='named'),self.cache,train=True)
        for case in held_out(repeats=4):
            if case.mode in ('known','alternative','permuted','branch_pressure'):
                result=run(replace(case,intent='named'),self.cache)
                self.assertTrue(result.success)
                self.assertEqual(result.calls,0)

    def test_hybrid_matches_adaptive_held_out(self):
        store=SegmentStore()
        try:
            for exercise in training():
                play(exercise,store,arm='adaptive',learn=True)
                run(replace(exercise,intent='named'),self.cache,train=True)
            a,b=paired(held_out(repeats=4),self.cache,store)
            self.assertEqual([x.success for x in a],[x.success for x in b])
            self.assertTrue(all(x.wrong==x.wrong_scope==x.after_stop==0 for x in b))
            self.assertLess(sum(x.calls for x in b),sum(x.calls for x in a))
        finally:
            store.close()


if __name__=='__main__':
    unittest.main()
