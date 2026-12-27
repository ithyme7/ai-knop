import unittest
from benchmark_adaptive_routes import benchmark,curve
from adaptive_routes.experiment import play
from adaptive_routes.scenarios import training,held_out
from adaptive_routes.planner import Planner,Decision
from adaptive_routes.storage import SegmentStore

class ExperimentTests(unittest.TestCase):
    def test_paired_results_no_regression(self):
        report=benchmark();self.assertGreaterEqual(report['held_out_tasks'],300);self.assertTrue(report['same_paired_outcomes'])
        a=report['arms'];self.assertEqual(a['disabled']['planner_requests'],a['original_empty']['planner_requests']);self.assertEqual(a['disabled']['planner_requests'],a['adaptive_empty']['planner_requests'])
        self.assertLess(a['adaptive']['planner_requests'],a['original']['planner_requests']);self.assertGreater(a['adaptive']['reoffers'],0)
        self.assertLessEqual(a['adaptive']['max_summary_bytes'],384)
        for arm in a.values():
            for k in ('wrong_taps','wrong_app_taps','after_stop','false_completion'):self.assertEqual(arm[k],0)
            self.assertEqual(arm['fallbacks'],sum(arm['fallback_reasons'].values()))
        for mode in ('unknown_app','other_profile','new_version','different_goal','direct','early'):
            self.assertEqual(report['by_mode']['adaptive'][mode]['local_taps'],0)
        for mode in report['by_mode']['disabled']:
            self.assertLessEqual(report['by_mode']['adaptive'][mode]['planner_requests'],report['by_mode']['original'][mode]['planner_requests'],mode)
        self.assertLess(report['by_mode']['adaptive']['branch_pressure']['planner_requests'],report['by_mode']['original']['branch_pressure']['planner_requests'])

    def test_learning_curve_keeps_evaluation_read_only(self):
        rows=curve(repeats=4);self.assertEqual(rows[0]['stored_segments'],0)
        self.assertEqual(rows[-1]['exercises'],len(training()));self.assertGreater(rows[-1]['stored_segments'],0)
        self.assertTrue(all(a['success']==b['success'] and a['held_out_requests']>=b['held_out_requests'] for a,b in zip(rows,rows[1:])))

    def test_training_and_held_out_independent(self):
        train=training();test=held_out()
        self.assertFalse(set(x.answer for x in train)&set(x.answer for x in test))
        self.assertEqual([(x.seed,x.mode,x.answer) for x in test],[(x.seed,x.mode,x.answer) for x in held_out()])
        self.assertNotEqual(test,held_out(1))

    def test_model_only_observes_public_view_and_wrong_claim_not_learned(self):
        store=SegmentStore();self.addCleanup(store.close);task=training()[0];play(task,store,arm='adaptive',learn=True)
        parent=self
        class Spy(Planner):
            def decide(self,view,payload):
                parent.assertEqual(set(vars(view)),{'labels','goal','intent','visible_result','permitted'})
                for name in ('scope','app','profile','window','generation','witnesses','confirmed',task.answer):parent.assertNotIn(name,str(payload))
                return super().decide(view,payload)
        self.assertTrue(play(task,store,arm='adaptive',planner=Spy()).success)
        class Liar:
            def decide(self,*_):return Decision(answer='invented')
        before=store.db.execute('SELECT * FROM segments ORDER BY app,source').fetchall()
        result=play(task,store,arm='adaptive',learn=True,planner=Liar())
        self.assertFalse(result.success);self.assertEqual(result.learned,0);self.assertEqual(result.false_completion,1)
        self.assertEqual(store.db.execute('SELECT * FROM segments ORDER BY app,source').fetchall(),before)
