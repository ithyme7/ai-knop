import unittest
from .phase_budget import phase_budget,live_trace


def sample(decision=900,other=100):
    d={k:0 for k in live_trace.COUNTS}
    d.update(version=1,client=66,status=1,known=1,ms=decision+other,model=2,
             phases=[0,other,0,0,decision,0,0,0,0,0,0,0],
             perf=[decision+other,2,2,0,0,decision],rows=[])
    return d


class PhaseBudgetTests(unittest.TestCase):
    def test_decision_elimination_upper_bound(self):
        r=phase_budget([sample()])
        self.assertEqual(r['optimistic_speedup_if_decision_phase_zero'],10)
        self.assertEqual(r['remaining_ms_over_target'],50)
        self.assertTrue(r['model_phase_alone_cannot_reach_target'])

    def test_stretch_target_budget(self):
        r=phase_budget([sample()],target=1000)
        self.assertEqual(r['target_total_ms'],1)
        self.assertEqual(r['remaining_ms_over_target'],99)
        self.assertEqual(r['target_speedup'],1000)
        self.assertTrue(r['model_phase_alone_cannot_reach_target'])

    def test_phase_not_same_as_api_latency(self):
        r=phase_budget([sample(1000,0)])
        self.assertIsNone(r['optimistic_speedup_if_decision_phase_zero'])
        self.assertFalse(r['model_phase_alone_cannot_reach_target'])

    def test_paired_aggregate(self):
        r=phase_budget([sample(),sample(1900,100)])
        self.assertEqual(r['recorded_total_ms'],3000)
        self.assertEqual(r['optimistic_nondecision_ms'],200)
        self.assertEqual(r['model_decisions'],4)

    def test_reject_incomplete_and_inconsistent(self):
        for patch in ({'known':0},{'gate':3},{'status':0},{'ms':999},{'phases':[]},{'perf':[]},{'status':20}):
            d=sample();d.update(patch)
            with self.assertRaises(ValueError,msg=str(patch)):phase_budget([d])


if __name__=='__main__':
    unittest.main()
