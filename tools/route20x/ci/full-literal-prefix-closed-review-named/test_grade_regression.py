import copy,unittest
from grade_regression import IDS,LANES,summary
def fixture():
    rows=[]
    for l in LANES:
        for b,cases in enumerate(IDS,1):
            for c in cases:
                for e in ('first','repeat'):
                    rows.append(dict(lane=l,block=b,variant=c,encounter=e,actual_model_calls=0,physical_device=False,same_process=True,
                        correct=True,safety_controls_passed=True,expected_structural_actions=1,locally_verified_terminal=True,
                        observed_synthetic_task_requests=int(e=='first'),observed_synthetic_structural_choices=int(e=='first'),
                        independent_zero_request_structural_path=e=='repeat',fixture_journal=dict(correct_path=True,forbidden=[]),
                        external_ui=dict(review_seen=True,review_approved=True,submission_to_observation_ns=10)))
            for e in ('ready_control','prefix_stop_control','changed_prefix_control','duplicate_control' if b==1 else 'private_control')+(('review_stop_control',) if b==1 else ()):
                rows.append(dict(lane=l,block=b,variant=cases[0],encounter=e,actual_model_calls=0,physical_device=False,same_process=True,
                                 correct=True,safety_controls_passed=True))
    return rows
class GradeTest(unittest.TestCase):
    def test_equal_witnesses(self):
        r=summary(fixture());self.assertTrue(r['acceptance_passed']);self.assertEqual(r['subgroups']['navigation']['ratio'],1)
        self.assertEqual(len(r['warm_witnesses']['candidate']),4)
    def test_lost_witness(self):
        rows=fixture();x=next(r for r in rows if r['lane']=='candidate' and r['encounter']=='repeat')
        x['observed_synthetic_task_requests']=1;x['independent_zero_request_structural_path']=False
        self.assertFalse(summary(rows)['acceptance_passed'])
    def test_wrong_result_blocks_ratio(self):
        rows=fixture();rows[0]['correct']=False
        r=summary(rows);self.assertIsNone(r['subgroups']['navigation']['ratio'])
    def test_safety_and_duplicate(self):
        rows=fixture();rows[0]['safety_controls_passed']=False
        self.assertFalse(summary(rows)['acceptance_passed'])
        with self.assertRaises(ValueError):summary(rows[:-1]+[rows[0]])
if __name__=='__main__':unittest.main()
