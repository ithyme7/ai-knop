import copy,unittest
from preview_clock import bind,parse,MILESTONES,PREVIEWS
class Tests(unittest.TestCase):
 def setUp(self):
  self.row=dict(correct=True,safety_controls_passed=True,same_process=True,external_ui=dict(submission_clock_ns=100,submission_to_observation_ns=120))
  self.events=list(zip((101,102,105,110,112,118,120,125,190,195,200),MILESTONES))
  self.events+= [(130,'preview_start'),(135,'nonpreview'),(140,'preview_review_presentation'),(150,'nonpreview'),(160,'preview_approved_dispatch'),(165,'nonpreview')]
  self.events.sort()
 def test_complete(self):
  answer=bind(self.events,self.row);self.assertEqual(answer['status'],'bound')
  self.assertEqual(sum(answer['preview_ns'].values()),20);self.assertEqual(answer['nonpreview_ns'],45)
  self.assertEqual(sum(answer['stages_ns'].values()),120)
  self.assertEqual(answer['stages_ns']['catalog_ns'],5)
 def test_ambiguity(self):
  for change in (self.events[:-1],sorted(self.events+[(130,'run_start')]),sorted(self.events+[(110,'preview_start')]),list(reversed(self.events))):
   self.assertNotEqual(bind(change,self.row)['status'],'bound')
 def test_independent_gate(self):
  for k in ('correct','safety_controls_passed','same_process'):
   row=copy.deepcopy(self.row);row[k]=False;self.assertEqual(bind(self.events,row)['status'],'not_independently_correct')
  row=copy.deepcopy(self.row);row['external_ui']['submission_to_observation_ns']=1;self.assertNotEqual(bind(self.events,row)['status'],'bound')
 def test_log_pid(self):
  self.assertEqual(parse('I/PreviewClockDiag( 42): PC 100 submit_enter\nI/PreviewClockDiag( 43): PC 101 run_start\nrandom private payload',42),[(100,'submit_enter')])
  for bad in ('I/PreviewClockDiag( 42): PC 1 not_allowed','I/PreviewClockDiag( 42): malformed','I/PreviewClockDiag( 42): PC 2 run_start\nI/PreviewClockDiag( 42): PC 1 run_stop'):
   with self.assertRaises(ValueError):parse(bad,42)
 def test_every_preview(self):
  events=self.events[:];events=[v for v in events if v[1] in MILESTONES];events+= [(130+i,'preview_'+kind) for i,kind in enumerate(PREVIEWS)]+[(140,'nonpreview')]
  a=bind(sorted(events),self.row);self.assertEqual(a['status'],'bound');self.assertEqual(set(a['preview_ns']),set(PREVIEWS));self.assertEqual(sum(a['preview_ns'].values()),10)
if __name__=='__main__':unittest.main()
