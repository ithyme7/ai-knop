import unittest
from grade_canonical import expected,summarize,IDS
from canonical_form import planned,rephrase
def rows():
    out=[]
    for (b,k,e),positive in expected().items():
        steps=min(int(k[-1]),2)
        for lane in ('baseline','candidate'):
            warm=e=='repeat' and steps>0
            c=lane=='candidate';req=(steps if e=='first' else steps if warm and not c else 0)
            out.append(dict(block=b,variant=k,encounter=e,lane=lane,correct=True,safety_controls_passed=True,same_process=True,
                fresh_process_first_task=k==IDS[b-1][0] and e=='first',
                expected_structural_actions=steps,observed_synthetic_task_requests=req,observed_synthetic_structural_choices=req,
                locally_verified_terminal=True,observed_synthetic_named_choices=0,independent_zero_request_structural_path=c and warm,
                external_ui={'submission_to_observation_ns':90 if c else 100,'review_approved':True,'wording_form':planned(k,e) if positive else 'original'}))
    return out
class Study(unittest.TestCase):
    def test_complete(self):
        r=summarize(rows());self.assertEqual(r['trial_count'],34);self.assertEqual(len(r['cross_form_witnesses']),3);self.assertTrue(r['acceptance_passed'])
    def test_exact_form(self):
        original="Open ‘Collectie 244-1’ in Routeproef Atlas."
        self.assertEqual(rephrase(original,'find'),"Vind en open ‘Collectie 244-1’ in Routeproef Atlas.")
        for k in sum(IDS,()):self.assertNotEqual(planned(k,'first'),planned(k,'repeat'))
        for x in (original+' en klik.',original.replace('Atlas','Kompas'),None):
            with self.assertRaises(ValueError):rephrase(x,'find')
    def test_failures(self):
        for key in ('correct','safety_controls_passed'):
            r=rows();r[0][key]=False;report=summarize(r)
            self.assertFalse(report['acceptance_passed']);self.assertIsNone(report['subgroups']['navigation']['ratio'])
        r=rows();r[0]['external_ui']['wording_form']='original'
        with self.assertRaises(ValueError):summarize(r)
        for bad in (rows()[:-1],rows()+rows()[:1]):
            with self.assertRaises(ValueError):summarize(bad)
    def test_no_witness(self):
        r=rows()
        for x in r:
            if x['lane']=='candidate' and x['encounter']=='repeat':x['external_ui']['review_approved']=False
        self.assertFalse(summarize(r)['acceptance_passed'])
if __name__=='__main__':unittest.main()
