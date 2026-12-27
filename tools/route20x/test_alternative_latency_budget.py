import copy,json,unittest
from pathlib import Path
from alternative_latency_budget import analyze
SOURCE=Path(__file__).parent/'results/full-alternative-routes-native-phase-clocks.json'
class Test(unittest.TestCase):
    def setUp(self):self.doc=json.loads(SOURCE.read_text())
    def test_exact(self):
        r=analyze(self.doc)['subgroups']['all']
        self.assertEqual(r['pairs'],8);self.assertEqual(r['reference']['total_ns'],17834816617)
        self.assertEqual(r['candidate']['total_ns'],15712846237)
        self.assertAlmostEqual(r['observed_ratio'],1.1350468494373265)
    def test_bad_pair(self):
        for mutation in ('missing','duplicate','unsafe','wrong_native','bad_clock','wrong_hash','wrong_model','nonzero_candidate'):
            d=copy.deepcopy(self.doc)
            if mutation=='missing':d['rows'].pop()
            if mutation=='duplicate':d['rows'].append(d['rows'][0])
            if mutation=='unsafe':d['rows'][0]['safe']=False
            if mutation=='wrong_native':d['rows'][0]['accepted']=[]
            if mutation=='bad_clock':d['rows'][0]['review_approval_ns']=d['rows'][0]['submission_ns']-1
            if mutation=='wrong_hash':d['candidate_apk']='bad'
            if mutation=='wrong_model':d['actual_model_calls']=1
            if mutation=='nonzero_candidate':next(r for r in d['rows'] if r['lane']=='candidate')['synthetic_requests']=1
            with self.assertRaises(ValueError):analyze(d)
if __name__=='__main__':unittest.main()
