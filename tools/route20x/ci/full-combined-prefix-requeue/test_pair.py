import ast,copy,unittest
from pathlib import Path
# Pure summary code only: no emulator imports or device interactions.
module=ast.parse((Path(__file__).parent/'requeue_probe.py').read_text())
nodes=[n for n in module.body if isinstance(n,ast.FunctionDef) and n.name in ('paired','metrics') or isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='ROUTES' for t in n.targets)]
ns={};exec(compile(ast.Module(body=nodes,type_ignores=[]),'summary','exec'),ns)
class PairTests(unittest.TestCase):
 def rows(self):
  return [dict(route=route,encounter=e,lane='read' if e=='read' else 'sham' if e=='sham' else 'navigation',correct=True,safety_controls_passed=True,same_process=True,observed_synthetic_task_requests=0,independent_zero_request_structural_path=e not in ('read','sham','train'),external_ui={'submission_to_observation_ns':200}) for route in ns['ROUTES'] for e in ('train','before_read','read','after_read','before_sham','sham','after_sham')]
 def test_valid(self):
  a=self.rows();b=copy.deepcopy(a)
  for r in b:r['external_ui']['submission_to_observation_ns']=100
  p=ns['paired'](a,b);self.assertEqual(p['all_navigation']['pairs'],20);self.assertEqual(p['repeat_navigation']['pairs'],16);self.assertEqual(p['read']['ratio'],2);self.assertEqual(p['all_navigation']['ratio'],2);self.assertEqual(len(ns['metrics'](b)['witnesses']),4)
 def test_invalid_cohort(self):
  a=self.rows();b=copy.deepcopy(a);b[0]['correct']=False;b[0]['independent_correct']=True
  p=ns['paired'](a,b);self.assertIsNone(p['all_navigation']['ratio']);self.assertEqual(p['repeat_navigation']['ratio'],1);self.assertEqual(ns['metrics'](b)['correct'],28);self.assertEqual(ns['metrics'](b)['strict'],27)
  b[2]['external_ui']['submission_to_observation_ns']=None;self.assertIsNone(ns['paired'](a,b)['read']['ratio'])
 def test_missing(self):
  a=self.rows();b=copy.deepcopy(a);b.pop()
  with self.assertRaises(AssertionError):ns['paired'](a,b)
if __name__=='__main__':unittest.main()
