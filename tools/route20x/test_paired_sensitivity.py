import copy,json,unittest
from pathlib import Path
from paired_sensitivity import STUDIES,analyze
HERE=Path(__file__).resolve().parent
def sample():
    file,run,ref,cand=STUDIES['prefix-first']
    return json.loads((HERE/'results'/file).read_text()),run,ref,cand
class Sensitivity(unittest.TestCase):
    def test_exact_historical_archive(self):
        d,r,b,c=sample();p=analyze(d,r,b,c,True)
        self.assertEqual(p['first_encounter_process_fresh']['pairs'],2)
        self.assertEqual(p['first_encounter_process_warm']['pairs'],2)
        self.assertEqual(p['repeated_encounter_same_process']['pairs'],4)
        self.assertEqual(p['replay_evidence']['independent_warm_replays'],[])
        self.assertIs(p['replay_evidence']['learning_speed_attributable'],False)
    def test_all_archives(self):
        for name,(f,r,b,c) in STUDIES.items():
            d=json.loads((HERE/'results'/f).read_text())
            x=analyze(d,r,b,c,name.startswith('prefix-'))
            for k in ('first_encounter_process_fresh','first_encounter_process_warm','repeated_encounter_same_process'):
                self.assertGreater(x[k]['total_ratio'],0)
                self.assertLessEqual(x[k]['pair_ratio_range'][0],x[k]['median_paired_ratio'])
                self.assertGreaterEqual(x[k]['pair_ratio_range'][1],x[k]['median_paired_ratio'])
    def test_corrected_archive_one_witness(self):
        f,r,b,c=STUDIES['prefix-unicode'];d=json.loads((HERE/'results'/f).read_text())
        x=analyze(d,r,b,c,True)
        self.assertEqual(x['replay_evidence']['independent_warm_replays'],[dict(block=1,variant='case-0001',steps=1)])
        self.assertIsNone(x['replay_evidence']['learning_speed_attributable'])
    def test_bad_pair_refuses_even_if_others_fast(self):
        for k,v in (('correct',False),('safety_controls_passed',False),('physical_device',True),('actual_model_calls',1),
                ('fresh_process_first_task',True),('block',3),('wire_sequence_contiguous',False),('same_process',False),('observed_synthetic_task_requests',False)):
            d,r,b,c=sample();row=next(x for x in d['trials'] if x['encounter']=='repeat');row[k]=v
            with self.subTest(k=k),self.assertRaises(ValueError):analyze(d,r,b,c,True)
        d,r,b,c=sample();d['trials'].remove(next(x for x in d['trials'] if x['encounter']=='first'))
        with self.assertRaises(ValueError):analyze(d,r,b,c,True)
    def test_no_wrong_reference_or_invalid_clock(self):
        d,r,b,c=sample()
        with self.assertRaises(ValueError):analyze(d,r,c,b,True)
        for v in (0,-1,False,'100'):
            d,r,b,c=sample();next(x for x in d['trials'] if x['encounter']=='repeat')['external_ui']['submission_to_observation_ns']=v
            with self.assertRaises(ValueError):analyze(d,r,b,c,True)
if __name__=='__main__':unittest.main()
