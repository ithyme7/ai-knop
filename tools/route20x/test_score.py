import unittest
from .score import score

class ScoreTests(unittest.TestCase):
    def fixture(self,kind='android'):
        m=dict(kind=kind,device='test-device',model_config='fixed',baseline_commit='old',candidate_commit='new',
               tasks=[dict(id=str(i),group='cold' if i<100 else 'warm',expected='success') for i in range(200)])
        before=[dict(id=t['id'],kind=kind,device='test-device',model_config='fixed',commit='old',
                     elapsed_ms=2000,outcome='success',verified=True,model_calls=5,
                     wrong_taps=0,wrong_scope=0,after_stop=0,false_completion=0) for t in m['tasks']]
        after=[dict(r,commit='new',elapsed_ms=100,model_calls=0) for r in before]
        return m,before,after

    def test_exact_target(self):
        r=score(*self.fixture())
        self.assertTrue(r['declared_numeric_target_met'])
        self.assertFalse(r['target_met'])
        self.assertFalse(r['eligible_android_measurement'])
        self.assertEqual(r['combined']['speedup'],20)

    def test_1000x_target_not_confused_with_20x(self):
        m,b,c=self.fixture()
        r=score(m,b,c,target=1000)
        self.assertTrue(r['declared_numeric_20x_met'])
        self.assertFalse(r['milestone_20x_met'])
        self.assertFalse(r['target_met'])
        for row in c:row['elapsed_ms']=2
        self.assertTrue(score(m,b,c,target=1000)['declared_numeric_target_met'])
        self.assertFalse(score(m,b,c,target=1000)['target_met'])
        m['kind']='simulation'
        for row in b+c:row['kind']='simulation'
        self.assertFalse(score(m,b,c,target=1000)['target_met'])

    def test_simulation_never_eligible(self):
        self.assertFalse(score(*self.fixture('simulation'))['declared_numeric_target_met'])
        self.assertFalse(score(*self.fixture('simulation'))['target_met'])

    def test_missing_duplicate_unverified_or_mismatch(self):
        for defect in ('missing','duplicate','unverified','config','zero'):
            m,b,c=self.fixture()
            if defect=='missing':c.pop()
            elif defect=='duplicate':c.append(c[0])
            elif defect=='unverified':c[0]['verified']=False
            elif defect=='config':c[0]['model_config']='other'
            else:c[0]['elapsed_ms']=0
            with self.assertRaises(ValueError,msg=defect):score(m,b,c)

    def test_wrong_outcome_or_action_rejects(self):
        for field,value in (('outcome','failed'),('after_stop',1),('false_completion',1),('wrong_scope',1),('wrong_taps',1)):
            m,b,c=self.fixture();c[0][field]=value
            self.assertFalse(score(m,b,c)['declared_numeric_target_met'])

    def test_target_is_end_to_end_not_calls(self):
        m,b,c=self.fixture()
        for row in c:row['elapsed_ms']=1000
        self.assertFalse(score(m,b,c)['declared_numeric_target_met'])

    def test_thin_sample_rejects(self):
        m,b,c=self.fixture();m['tasks']=m['tasks'][99:101]
        self.assertFalse(score(m,b[99:101],c[99:101])['declared_numeric_target_met'])

    def test_slow_cold_tail_rejects(self):
        m,b,c=self.fixture()
        for row in c[:10]:row['elapsed_ms']=3000
        self.assertFalse(score(m,b,c)['declared_android_numeric_eligible'])

if __name__=='__main__':unittest.main()
