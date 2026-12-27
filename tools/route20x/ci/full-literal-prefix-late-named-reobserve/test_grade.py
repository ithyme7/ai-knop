import unittest
from grade_late_named import expected,summarize,IDS
def rows():
    out=[]
    for (b,k,e),positive in expected().items():
        steps=int(k[-1]);steps=min(steps,2)
        for lane in ('baseline','candidate'):
            warm=e=='repeat' and steps>0
            c=lane=='candidate'
            req=0 if c else int(warm)
            out.append(dict(block=b,variant=k,encounter=e,lane=lane,correct=True,safety_controls_passed=True,same_process=True,
                fresh_process_first_task=k==IDS[b-1][0] and e=='first',
                expected_structural_actions=steps,observed_synthetic_task_requests=req,observed_synthetic_structural_choices=0,
                observed_synthetic_named_choices=req,independent_zero_request_structural_path=c and warm,
                external_ui={'submission_to_observation_ns':90 if c else 100}))
    return out
class Study(unittest.TestCase):
    def test_complete(self):
        r=summarize(rows());self.assertEqual(r['trial_count'],34);self.assertEqual(r['subgroups']['warm_structural']['planned'],3);self.assertTrue(r['acceptance_passed'])
    def test_failures(self):
        for key in ('correct','safety_controls_passed'):
            r=rows();r[0][key]=False;report=summarize(r)
            self.assertFalse(report['acceptance_passed']);self.assertIsNone(report['subgroups']['navigation']['ratio'])
        for bad in (rows()[:-1],rows()+rows()[:1]):
            with self.assertRaises(ValueError):summarize(bad)
    def test_regression(self):
        r=rows();w=next(x for x in r if x['lane']=='candidate' and x['encounter']=='repeat' and x['expected_structural_actions']>0)
        w['observed_synthetic_named_choices']=100
        self.assertFalse(summarize(r)['acceptance_passed'])
        r=rows();w=next(x for x in r if x['lane']=='candidate' and x['encounter']=='first')
        w['external_ui']['submission_to_observation_ns']=10000
        self.assertFalse(summarize(r)['acceptance_passed'])
if __name__=='__main__':unittest.main()
