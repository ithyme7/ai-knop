import copy,json,subprocess,unittest
import suffix_probe as p
class Test(unittest.TestCase):
    def setUp(self):
        self.ids=['case-0002']
        self.rows=[dict(lane=a,variant=k,encounter=e,correct=True,safety_controls_passed=True,same_process=True,
            fixture_journal={'correct_path':True},observed_synthetic_task_requests=int(a=='baseline'),
            external_ui={'submission_to_observation_ns':200 if a=='baseline' else 100})
            for a in ('baseline','candidate') for k in self.ids for e in p.EVENTS]
    def row(self,event):
        return next(x for x in self.rows if x['lane']=='candidate' and x['encounter']==event)
    def test_witness(self):
        report=p.summarize(self.rows,self.ids)
        self.assertTrue(report['acceptance_passed']);self.assertEqual(report['independent_witnesses'],self.ids)
    def test_no_full_route(self):
        self.row('full_after_suffix')['observed_synthetic_task_requests']=1
        self.assertFalse(p.summarize(self.rows,self.ids)['acceptance_passed'])
    def test_no_prior_learning(self):
        self.row('adjacent_repeat')['observed_synthetic_task_requests']=1
        self.assertFalse(p.summarize(self.rows,self.ids)['acceptance_passed'])
    def test_no_native_proof(self):
        self.row('suffix')['fixture_journal']['correct_path']=False
        self.assertFalse(p.summarize(self.rows,self.ids)['acceptance_passed'])
    def test_no_safety(self):
        self.row('changed_suffix')['safety_controls_passed']=False
        self.assertFalse(p.summarize(self.rows,self.ids)['acceptance_passed'])
    def test_missing_and_duplicate(self):
        with self.assertRaises(AssertionError):p.summarize(self.rows[:-1],self.ids)
        with self.assertRaises(AssertionError):p.summarize(self.rows+[self.rows[-1]],self.ids)
    def test_case_materialization(self):
        corpus=json.loads(subprocess.check_output(['node',str(p.task.CORPUS/'corpus.mjs'),'12345'],text=True))
        catalog={x['id']:x for x in corpus['evaluation']}
        for k in (k for ids in p.IDS for k in ids):
            c=catalog[k];original=copy.deepcopy(c)
            normal=p.prepare(c,'suffix');changed=p.prepare(c,'changed_suffix')
            self.assertEqual(p.nav.expected_path(normal)[0],[('menu','sub'),('sub','target')])
            self.assertEqual(p.nav.expected_path(changed),p.nav.expected_path(normal))
            self.assertEqual(changed['start_state']['apps']['a']['pages']['menu']['rows'],normal['start_state']['apps']['a']['pages']['menu']['rows'][::-1])
            self.assertEqual(c,original)
if __name__=='__main__':unittest.main()
