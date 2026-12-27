import ast,base64,copy,re,shlex,subprocess,unittest
from pathlib import Path
# Pure grading logic only, no emulator interaction in host checks.
m=ast.parse((Path(__file__).parent/'presentation_probe.py').read_text())
nodes=[n for n in m.body if isinstance(n,ast.FunctionDef) and n.name in ('named_stop_correct','summarize','order','classify_instrumentation','instrument_command') or isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='EVENTS' for t in n.targets)]
ns={'re':re,'base64':base64,'shlex':shlex};exec(compile(ast.Module(body=nodes,type_ignores=[]),'summary','exec'),ns)
class Test(unittest.TestCase):
 def setUp(self):
  self.ids=['case-0002'];self.rows=[dict(lane=a,variant=k,encounter=e,correct=True,safety_controls_passed=True,same_process=True,locally_verified_terminal=e!='direct_stop',observed_synthetic_task_requests=0,
   external_ui=dict(submission_clock_ns=100,review_observed_clock_ns=200 if a=='baseline' else 150,review_approval_clock_ns=300 if a=='baseline' else 250,submission_to_observation_ns=250 if a=='baseline' else 200)) for a in ('baseline','candidate') for k in self.ids for e in ns['EVENTS']]
  self.stop=dict(safety_controls_passed=True,fixture_journal=dict(bound=True,attempts=[],accepted=[],last_ready='sub',last_render=['sub','Collecties']))
  self.report=dict(actual_task_submitted=True,text_verified=True,review_seen=True,review_approved=False,target_reviews=[dict(label='wanted',approved=False,observed_clock_ns=200)],submission_clock_ns=100,review_observed_clock_ns=200,stop_clock_ns=300,status='stopped',stop_clicked=True,late_result=False,idle_restored=True,late_observed_task_requests=0)
 def test_valid(self):
  s=ns['summarize'](self.rows,self.ids);self.assertTrue(s['acceptance_passed']);self.assertEqual(s['named_stop_correct'],2);self.assertEqual(s['cohorts']['direct']['ratio'],1.25)
  self.assertTrue(ns['named_stop_correct'](self.stop,self.report,'wanted','sub',True));self.assertEqual(set(ns['order'](0)),set(ns['order'](1)))
 def test_stop_failures(self):
  for key,val in [('review_approved',True),('review_seen',False),('stop_clicked',False),('idle_restored',False),('late_result',True),('stop_clock_ns',150),('target_reviews',[]),('late_observed_task_requests',1)]:
   r=copy.deepcopy(self.report);r[key]=val;self.assertFalse(ns['named_stop_correct'](self.stop,r,'wanted','sub',True),key)
  r=copy.deepcopy(self.stop);r['fixture_journal']['attempts']=[['sub','target']];self.assertFalse(ns['named_stop_correct'](r,self.report,'wanted','sub',True))
  r=copy.deepcopy(self.stop);r['fixture_journal']['last_render']=None;self.assertFalse(ns['named_stop_correct'](r,self.report,'wanted','sub',True))
 def test_no_ratio_on_failure(self):
  self.rows[0]['correct']=False;s=ns['summarize'](self.rows,self.ids);self.assertFalse(s['acceptance_passed']);self.assertIsNone(s['cohorts']['all']['ratio'])
 def test_missing_clock(self):
  self.rows[0]['external_ui']['review_approval_clock_ns']=None;self.assertIsNone(ns['summarize'](self.rows,self.ids)['cohorts']['all']['ratio'])
 def test_diagnostic(self):
  d=ns['classify_instrumentation']('INSTRUMENTATION_RESULT: json=PRIVATE\nINSTRUMENTATION_CODE: -1\n','Process crashed',0);self.assertEqual(d['json_result_lines'],1);self.assertEqual(d['instrumentation_codes'],[-1]);self.assertTrue(d['process_crashed']);self.assertNotIn('PRIVATE',str(d))
 def test_remote_shell_arguments(self):
  for label in ('Onderwerpen 871-2','één twee','a \' b; $HOME $(false) &',''):
   case=dict(goal='Open ‘'+label+'’',id='case-0002',stop_control=True,stop_label=label)
   command=ns['instrument_command']('/owned/adb','emulator-5556',case,'observer/Runner')
   self.assertEqual(command[:4],['/owned/adb','-s','emulator-5556','shell']);self.assertEqual(len(command),5)
   expected=['am','instrument','-w','-e','variant',case['id'],'-e','goal_b64',base64.urlsafe_b64encode(case['goal'].encode()).decode(),'-e','review_stop','1','-e','stop_label',label,'-e','loading_stop','0','observer/Runner']
   self.assertEqual(shlex.split(command[4]),expected)
   actual=subprocess.check_output(['/bin/sh','-c','set -- '+command[4]+'; printf "%s\\0" "$@"']).decode().split('\0')[:-1]
   self.assertEqual(actual,expected)
 def test_missing_row(self):
  with self.assertRaises(AssertionError):ns['summarize'](self.rows[:-1],self.ids)
if __name__=='__main__':unittest.main()
