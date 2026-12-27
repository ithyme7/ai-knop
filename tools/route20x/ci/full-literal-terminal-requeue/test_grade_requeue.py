import unittest
from grade_requeue import expected,summarize
def rows():
    out=[]
    for (b,i),(k,e) in expected().items():
        for lane in ('baseline','candidate'):
            c=lane=='candidate';fallback=e=='ready_control' and i==7 and not c
            out.append(dict(block=b,variant=k,encounter=e,trial_index=i,lane=lane,correct=not fallback,independent_terminal_correct=True,safety_controls_passed=True,same_process=True,
                fresh_process_first_task=i==0,observed_synthetic_task_requests=int(fallback),observed_synthetic_structural_choices=0,observed_synthetic_named_choices=0,
                locally_verified_terminal=not fallback,external_ui={'submission_to_observation_ns':90 if c else 100,'review_seen':False}))
    return out
class Study(unittest.TestCase):
    def test_complete(self):
        r=summarize(rows());self.assertEqual(r['trial_count'],62);self.assertEqual(r['subgroups']['ready']['planned'],16);self.assertTrue(r['acceptance_passed'])
    def test_missed_terminal(self):
        r=rows();r[0]['correct']=r[0]['independent_terminal_correct']=False;report=summarize(r)
        self.assertFalse(report['acceptance_passed']);self.assertIsNone(report['subgroups']['navigation']['ratio'])
    def test_invalid_claim(self):
        r=rows();x=next(i for i in r if i['encounter']=='ready_control' and i['correct']);x['observed_synthetic_task_requests']=1
        with self.assertRaises(ValueError):summarize(r)
    def test_same_ready(self):
        r=rows()
        for x in r:
            if x['encounter']=='ready_control':x['correct']=x['locally_verified_terminal']=True;x['observed_synthetic_task_requests']=0
        self.assertTrue(summarize(r)['acceptance_passed'])
    def test_candidate_fallback(self):
        r=rows();x=next(i for i in r if i['encounter']=='ready_control' and i['lane']=='candidate')
        x['correct']=x['locally_verified_terminal']=False;x['observed_synthetic_task_requests']=1
        report=summarize(r);self.assertFalse(report['acceptance_passed']);self.assertFalse(report['mechanism_witnessed'])
    def test_missing(self):
        for bad in (rows()[:-1],rows()+rows()[:1]):
            with self.assertRaises(ValueError):summarize(bad)
if __name__=='__main__':unittest.main()
