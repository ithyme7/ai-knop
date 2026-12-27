import copy,unittest
from grade_heldout import IDS,expected,summarize
def fixture():
    rows=[]
    for k,cat in expected().items():
        block,case,encounter=k
        for lane in ('baseline','candidate'):
            rows.append(dict(block=block,variant=case,encounter=encounter,category=cat,lane=lane,
                correct=True,safety_controls_passed=True,same_process=True,fresh_process_first_task=case==IDS[block-1][0] and encounter=='first',
                independent_zero_request_structural_path=False,observed_synthetic_task_requests=2,observed_synthetic_structural_choices=1,
                locally_verified_terminal=True,expected_structural_actions=1,external_ui=dict(submission_to_observation_ns=200 if lane=='baseline' else 100)))
    return rows
class Grade(unittest.TestCase):
    def test_pairs(self):
        r=summarize(fixture())['subgroups']
        self.assertEqual(len(expected()),41)
        self.assertEqual(r['navigation']['planned'],32)
        self.assertEqual(r['navigation']['ratio'],2)
        self.assertEqual(r['named_navigation']['planned'],16)
        self.assertEqual(r['dynamic_navigation']['planned'],16)
        self.assertEqual(r['fresh_process_first']['planned'],2)
        self.assertEqual(r['later_first_in_process']['planned'],14)
        self.assertEqual(r['controls']['planned'],9)
        self.assertIsNone(r['controls']['ratio'])
    def test_failed_outcome(self):
        a=fixture();a[1]['correct']=False
        r=summarize(a)['subgroups']
        self.assertIsNone(r['navigation']['ratio'])
        self.assertIsNone(r['named_navigation']['ratio'])
        self.assertEqual(r['dynamic_navigation']['ratio'],2)
        self.assertEqual(r['navigation']['candidate_correct'],31)
    def test_integrity(self):
        for key,value in [('category','fake'),('variant','case-0000'),('same_process',False),('fresh_process_first_task',False)]:
            a=fixture();a[0][key]=value
            with self.assertRaises(AssertionError):summarize(a)
        for a in (fixture()[:-1],fixture()+[fixture()[0]]):
            with self.assertRaises(AssertionError):summarize(a)
        a=fixture();a[0]['external_ui']['submission_to_observation_ns']=0
        with self.assertRaises(AssertionError):summarize(a)
if __name__=='__main__':unittest.main()
