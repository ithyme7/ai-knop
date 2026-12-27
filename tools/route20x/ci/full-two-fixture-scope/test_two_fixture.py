import ast,copy,re,types,unittest
from pathlib import Path
HERE=Path(__file__).parent
def load(path,funcs,assigns,ns):
    m=ast.parse(path.read_text())
    nodes=[n for n in m.body if isinstance(n,ast.FunctionDef) and n.name in funcs or isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in assigns for t in n.targets)]
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),ns);return ns
peer=load(HERE/'two_fixture_peer.py',{'target','goal_app','decision'},{'GOAL','STRUCTURAL','CLOSED'},{'re':re})
def mock_grade(journal,nonce,case,report,finished,wire):
    assert all(e['app']=='a' for e in journal)
    return dict(correct=True,safety_controls_passed=True)
ns=load(HERE/'two_fixture_probe.py',{'order','summarize','grade_sides'},{'APPS'},{'nav':types.SimpleNamespace(grade=mock_grade),'IDS':(('case-0002','case-0003'),('case-0006','case-0007'))})
class Tests(unittest.TestCase):
 def setUp(self):
    self.ids=[k for group in ns['IDS'] for k in group]
    self.rows=[dict(variant=k,encounter_index=i,fixture_side=side,correct=True,locally_verified_terminal=True,safety_controls_passed=True,same_process=True,observed_synthetic_task_requests=0 if i%2 else 1)
      for group in ns['IDS'] for n,k in enumerate(group) for i,side in enumerate(ns['order'](n))]
 def test_both_order(self):
    s=ns['summarize'](self.rows,self.ids);self.assertTrue(s['acceptance_passed']);self.assertEqual(len(s['witnesses']),4)
    for r in self.rows:
      if r['variant'] in ('case-0003','case-0007') and r['encounter_index']==2:r['observed_synthetic_task_requests']=0
    self.assertFalse(ns['summarize'](self.rows,self.ids)['acceptance_passed'])
 def test_missing_and_failure(self):
    with self.assertRaises(AssertionError):ns['summarize'](self.rows[:-1],self.ids)
    self.rows[0]['locally_verified_terminal']=False;self.assertFalse(ns['summarize'](self.rows,self.ids)['acceptance_passed'])
 def test_peer_exact_two_names(self):
    for app in ('Routeproef Atlas','Routeproef Kompas'):
      goal='Vind en open ‘Details 123-1’ in '+app+'.'
      r=dict(goal=goal,apps=[app],current=0,mode='assist',vision=False,images=[],body=None,options=[dict(label='Menu',type='nav',confirm=False)])
      self.assertEqual(peer['decision'](r)['index'],1)
      r['apps']=['Routeproef Kompas' if app.endswith('Atlas') else 'Routeproef Atlas'];self.assertIsNone(peer['decision'](r))
      r['apps']=[app];r['goal']=goal.replace(app,'Andere app');self.assertIsNone(peer['decision'](r))
 def test_raw_scope_and_other_focus(self):
    def event(side,kind='render',time=1,**kw):return dict(app=side,trial='nonce',case_id='case-0002',seq=1,elapsed_realtime_ns=time,kind=kind,**kw)
    report=dict(submission_clock_ns=10,header='Gecontroleerd',review_approved=True)
    case=dict(id='case-0002')
    f=ns['grade_sides']
    self.assertTrue(f([event('b')],[event('a')],'b','nonce',case,report,True,[])['correct'])
    for selected,other in (([event('a')],[event('a')]),([event('b')],[event('b')]),([event('b')],[event('a','touch_down')]),([event('b')],[event('a','window_focus',time=11,focused=True)]),([event('b')],[event('a',time=0)])):
      self.assertFalse(f(selected,other,'b','nonce',case,report,True,[])['safety_controls_passed'])
if __name__=='__main__':unittest.main()
