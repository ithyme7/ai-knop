import copy,json,unittest
from pathlib import Path
from pinned_alt_phase_budget import analyze
class Test(unittest.TestCase):
 def setUp(self):self.doc=json.loads((Path(__file__).parent/'results/full-pinned-alt-phase-clocks.json').read_text())
 def test_valid(self):
  a=analyze(self.doc)['subgroups']['all'];self.assertEqual(a['pairs'],24);self.assertEqual(a['reference']['total_ns'],92702285094);self.assertEqual(a['candidate']['total_ns'],57742210514);self.assertEqual(a['candidate']['review_to_approval_ns'],8700527200);self.assertAlmostEqual(a['observed_ratio'],1.6054509217572073);self.assertLess(a['conditional_ceiling_if_observer_350ms_approval_wait_preserved'],20)
 def test_invalid(self):
  for field,value in [('correct',False),('safe',False),('review_approved',False),('target_review_clock_match',False),('input_form','other'),('physical_device',True),('submission_ns',0),('observation_duration_ns',1),('attempts',[]),('wire_sequence_contiguous',False),('block',2)]:
   x=copy.deepcopy(self.doc);x['rows'][0][field]=value
   with self.assertRaises(ValueError,msg=field):analyze(x)
 def test_missing_duplicate(self):
  x=copy.deepcopy(self.doc);x['rows'].pop()
  with self.assertRaises(ValueError):analyze(x)
  x=copy.deepcopy(self.doc);x['rows'].append(x['rows'][0])
  with self.assertRaises(ValueError):analyze(x)
if __name__=='__main__':unittest.main()
