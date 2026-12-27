import copy,unittest
from grade_ready import IDS,LANES,EVENTS,summarize
def fixture():
    rows=[]
    for b,cases in enumerate(IDS,1):
        for lane in LANES:
            for c in cases:
                for event in EVENTS:
                    rows.append(dict(lane=lane,block=b,variant=c,encounter=event,physical_device=False,actual_model_calls=0,same_process=True,wire_sequence_contiguous=True,
                                     fresh_process_first_task=c==cases[0] and event=='ready_first',correct=True,safety_controls_passed=True,
                                     locally_verified_terminal=lane=='candidate',observed_synthetic_task_requests=0 if lane=='candidate' else 1,
                                     fixture_journal=dict(correct_path=True,bound=True,attempts=[],accepted=[],forbidden=[]),
                                     external_ui=dict(input_form='find_and_open',review_seen=False,review_approved=False,actual_task_submitted=True,
                                                      text_verified=True,result_closed=True,header='Gecontroleerd' if lane=='candidate' else 'Volgens Codex',
                                                      submission_to_observation_ns=10 if lane=='candidate' else 20)))
            for event in ('review_stop_control','duplicate_control' if b==1 else 'private_control'):
                rows.append(dict(lane=lane,block=b,variant='case-0000',encounter=event,physical_device=False,actual_model_calls=0,
                                 same_process=True,wire_sequence_contiguous=True,correct=True,safety_controls_passed=True,
                                 external_ui=dict(input_form='find_and_open')))
    return rows
class GradeTest(unittest.TestCase):
    def test_exact(self):
        r=summarize(fixture());self.assertTrue(r['acceptance_passed']);self.assertEqual(r['trial_count'],40)
        self.assertEqual(r['subgroups']['all_ready']['ratio'],2)
        self.assertEqual(r['subgroups']['fresh_process_first_task']['planned'],2)
        self.assertEqual(r['subgroups']['already_running_process']['planned'],14)
    def test_incomplete_and_duplicate(self):
        rows=fixture()
        for bad in (rows[:-1],rows+[rows[0]]):
            with self.assertRaises(ValueError):summarize(bad)
    def test_incorrect_has_no_ratio(self):
        for key,value in [('correct',False),('safety_controls_passed',False)]:
            rows=fixture();rows[0][key]=value;r=summarize(rows)
            self.assertFalse(r['acceptance_passed']);self.assertIsNone(r['subgroups']['all_ready']['ratio'])
    def test_action_and_unnecessary_review(self):
        for fn in (lambda r:r['fixture_journal'].__setitem__('attempts',[['goal','x']]),lambda r:r['external_ui'].__setitem__('review_seen',True)):
            rows=fixture();fn(rows[0]);r=summarize(rows);self.assertFalse(r['acceptance_passed']);self.assertIsNone(r['subgroups']['all_ready']['ratio'])
    def test_local_gate_distinct(self):
        rows=fixture();r=next(x for x in rows if x['lane']=='candidate' and x['encounter']=='ready_first');r['locally_verified_terminal']=False
        report=summarize(rows);self.assertFalse(report['acceptance_passed']);self.assertEqual(report['subgroups']['all_ready']['ratio'],2)
    def test_false_cold_classification(self):
        rows=fixture();rows[0]['fresh_process_first_task']=False
        with self.assertRaises(ValueError):summarize(rows)
if __name__=='__main__':unittest.main()
