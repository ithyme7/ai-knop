import ast,copy,unittest,types
from pathlib import Path
from phase_accounting import parse_stop,bind_measurement,summarize_phase
EVENTS=('train_A','repeat_A','train_B','repeat_B','revisit_A','revisit_B')
class Test(unittest.TestCase):
 def setUp(self):
  self.frame=dict(kind='stop',seq=7,count=2,perf=[100,1,3,20,0,10],phases=[10,20,20,0,10,20,0,0,0,20,0,0],report='PRIVATE_NOT_RETAINED',key='SECRET_NOT_RETAINED')
  self.row=dict(correct=True,safety_controls_passed=True,same_process=True,external_ui={'submission_to_observation_ns':130000000},fixture_journal={'accepted':[1,2]},observed_synthetic_decision_requests=1)
 def test_valid(self):
  v=parse_stop(self.frame);self.assertEqual(v['status'],'valid');self.assertNotIn('report',v);self.assertNotIn('key',v)
  b=bind_measurement([v],self.row);self.assertEqual(b['status'],'bound');self.assertEqual(b['outer_minus_internal_ns'],30000000)
 def test_reject(self):
  for key,val in [('phases',[0]*12),('perf',[100,1,3,19,0,10]),('count',True),('count',129),('perf',[100,1,3,20,0,True]),('phases',[0]*11),('perf',[100,1,3,20,0,10,0])]:
   t=copy.deepcopy(self.frame);t[key]=val;self.assertEqual(parse_stop(t)['status'],'malformed',key)
  self.assertEqual(parse_stop(dict(kind='stop',seq=8))['status'],'missing')
 def test_bind(self):
  v=parse_stop(self.frame)
  self.assertEqual(bind_measurement([],self.row)['status'],'missing');self.assertEqual(bind_measurement([v,v],self.row)['status'],'ambiguous')
  for key,val,want in [('correct',False,'not_independently_correct'),('same_process',False,'not_independently_correct'),('observed_synthetic_decision_requests',0,'count_inconsistent'),('external_ui',{'submission_to_observation_ns':50000000},'clock_inconsistent')]:
   r=dict(self.row);r[key]=val;self.assertEqual(bind_measurement([v],r)['status'],want)
 def test_cohorts(self):
  v=bind_measurement([parse_stop(self.frame)],self.row)
  rows=[dict(self.row,lane=a,variant='case-0002',encounter=e,phase_accounting=v) for a in ('baseline','candidate') for e in EVENTS]
  s=summarize_phase(rows,['case-0002'],EVENTS);self.assertTrue(s['all']['all_telemetry_bound']);self.assertEqual(s['revisit']['candidate']['phases_ms']['scan'],40)
  rows[0]['phase_accounting']={'status':'missing'};s=summarize_phase(rows,['case-0002'],EVENTS);self.assertIsNone(s['all']['candidate']);self.assertTrue(s['revisit']['all_telemetry_bound'])
  with self.assertRaises(AssertionError):summarize_phase(rows[:-1],['case-0002'],EVENTS)
class PeerTest(unittest.TestCase):
 def test_no_extra_inflight_decode_or_duplicate_stop(self):
  class Parent:
   def __init__(self,key,expires):self.seq=0;self.requests=[]
   def receive(self,slot):
    if slot['seq']>self.seq:
     self.seq=slot['seq'];self.requests.append({'kind':slot['kind']})
    return 'original response'
  seen=[]
  def decode(slot):seen.append(slot['kind']);return slot
  m=ast.parse((Path(__file__).parent/'phase_probe.py').read_text());ns={'nav':types.SimpleNamespace(NavigationPeer=Parent),'decode':decode,'parse_stop':parse_stop}
  exec(compile(ast.Module(body=[x for x in m.body if isinstance(x,ast.ClassDef) and x.name=='PhasePeer'],type_ignores=[]),'peer','exec'),ns)
  p=ns['PhasePeer']('test',1)
  self.assertEqual(p.receive(dict(seq=1,kind='step')),'original response');self.assertEqual(seen,[])
  self.assertEqual(p.receive(dict(seq=2,kind='stop')),'original response');p.receive(dict(seq=2,kind='stop'))
  self.assertEqual(seen,['stop']);self.assertEqual(len(p.phase_frames),1)
if __name__=='__main__':unittest.main()
