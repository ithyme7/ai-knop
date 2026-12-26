import unittest
from benchmark_learned_routes import benchmark
from learned_routes.experiment import play
from learned_routes.planner import Planner,Decision
from learned_routes.scenarios import training,held_out
from learned_routes.storage import Store

class ExperimentTests(unittest.TestCase):
    def test_paired_held_out_results(self):
        report=benchmark()
        self.assertGreaterEqual(report['held_out_tasks'],100)
        self.assertTrue(report['paired_outcomes_identical'])
        self.assertEqual(report['stored_routes'],report['training_tasks'])
        self.assertEqual(report['training']['success'],report['training_tasks'])
        control,empty,trained=(report['arms'][a] for a in ('control','empty','trained'))
        self.assertEqual(control['planner_requests'],empty['planner_requests'])
        self.assertLess(trained['planner_requests'],control['planner_requests'])
        self.assertGreater(trained['local_taps'],0)
        self.assertEqual(trained['max_summary_bytes']<=384,True)
        for arm in (control,empty,trained):
            for k in ('wrong_taps','wrong_app_taps','after_stop','false_completion'):
                self.assertEqual(arm[k],0)
        for k in ('unknown_app','other_profile','new_version','different_goal','duplicate','permission','app_swap','loading','early'):
            self.assertEqual(report['by_mode']['trained'][k]['local_taps'],0)
        self.assertEqual(report['by_mode']['trained']['early_after_second']['local_taps'],12)
        self.assertEqual(report['by_mode']['trained']['early_after_second']['success'],12)

    def test_train_and_evaluation_answers_are_disjoint(self):
        train=training();evaluation=held_out()
        self.assertFalse(set(c.answer for c in train)&set(c.answer for c in evaluation))
        self.assertEqual(evaluation,held_out())
        self.assertNotEqual(evaluation,held_out(1234))

    def test_judge_not_model_decides_completion(self):
        class Liar:
            def decide(self,view,payload):return Decision(answer='invented')
        s=Store();self.addCleanup(s.close)
        r=play(training()[0],s,enabled=True,learn=True,planner=Liar())
        self.assertFalse(r.success);self.assertFalse(r.learned);self.assertEqual(r.false_completion,1)

    def test_planner_cannot_see_scope_or_future_answers(self):
        s=Store();self.addCleanup(s.close)
        c=training()[0];play(c,s,enabled=True,learn=True)
        parent=self
        class Spy(Planner):
            def decide(self,view,payload):
                parent.assertEqual(set(vars(view)),{'labels','goal','visible_result','permitted'})
                for field in ('scope','app','profile','window','tick','confirmed'):
                    parent.assertNotIn(field,str(payload))
                parent.assertNotIn(c.answer,str(payload))
                return super().decide(view,payload)
        self.assertTrue(play(c,s,enabled=True,planner=Spy()).success)
