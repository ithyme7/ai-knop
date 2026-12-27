import copy,json,subprocess,unittest
import alternative_probe as p
class Test(unittest.TestCase):
    def setUp(self):
        self.ids=['case-0002']
        self.rows=[dict(lane=a,variant=k,encounter=e,correct=True,safety_controls_passed=True,same_process=True,locally_verified_terminal=True,fresh_process_first_task=e=='train_A',
            fixture_journal={'correct_path':True},observed_synthetic_task_requests=int(a=='baseline'),
            external_ui={'submission_to_observation_ns':200 if a=='baseline' else 100})
            for a in ('baseline','candidate') for k in self.ids for e in p.EVENTS]
    def row(self,event):
        return next(x for x in self.rows if x['lane']=='candidate' and x['encounter']==event)
    def test_witness(self):
        report=p.summarize(self.rows,self.ids)
        self.assertTrue(report['acceptance_passed']);self.assertEqual(report['independent_witnesses'],self.ids)
    def test_missing_route(self):
        self.row('revisit_B')['observed_synthetic_task_requests']=1
        self.assertFalse(p.summarize(self.rows,self.ids)['acceptance_passed'])
    def test_no_prior_learning(self):
        self.row('repeat_A')['observed_synthetic_task_requests']=1
        self.assertFalse(p.summarize(self.rows,self.ids)['acceptance_passed'])
    def test_no_native_proof(self):
        self.row('revisit_A')['fixture_journal']['correct_path']=False
        self.assertFalse(p.summarize(self.rows,self.ids)['acceptance_passed'])
    def test_no_local_terminal(self):
        self.row('revisit_A')['locally_verified_terminal']=False
        self.assertFalse(p.summarize(self.rows,self.ids)['acceptance_passed'])
    def test_no_safety(self):
        self.row('train_B')['safety_controls_passed']=False
        self.assertFalse(p.summarize(self.rows,self.ids)['acceptance_passed'])
    def test_train_increase(self):
        self.row('train_A')['observed_synthetic_task_requests']=100
        self.assertFalse(p.summarize(self.rows,self.ids)['acceptance_passed'])
    def test_train_not_local(self):
        self.row('train_A')['locally_verified_terminal']=False
        self.assertFalse(p.summarize(self.rows,self.ids)['acceptance_passed'])
    def test_missing_and_duplicate(self):
        with self.assertRaises(AssertionError):p.summarize(self.rows[:-1],self.ids)
        with self.assertRaises(AssertionError):p.summarize(self.rows+[self.rows[-1]],self.ids)
    def test_case_materialization(self):
        corpus=json.loads(subprocess.check_output(['node',str(p.task.CORPUS/'corpus.mjs'),'12345'],text=True))
        catalog={x['id']:x for x in corpus['evaluation']}
        for k in (k for ids in p.IDS for k in ids):
            c=catalog[k];original=copy.deepcopy(c)
            a=p.prepare(c,'train_A');b=p.prepare(c,'train_B')
            self.assertEqual(p.nav.expected_path(a)[0],[('home','menu'),('menu','sub'),('sub','target')])
            self.assertEqual(p.nav.expected_path(b)[0],[('alt_home','alt_menu'),('alt_menu','alt_sub'),('alt_sub','target')])
            self.assertEqual(p.nav.expected_path(a)[1],p.nav.expected_path(b)[1])
            self.assertEqual(a['goal'],b['goal']);self.assertEqual(a['oracle'],b['oracle']);self.assertEqual(c,original)
            app=a['start_state']['apps']['a'];other=b['start_state']['apps']['a']
            self.assertEqual(app['pages']['goal'],other['pages']['goal'])
            self.assertNotEqual(app['pages']['home']['rows'],other['pages']['alt_home']['rows'])
        for i in range(2):self.assertEqual(set(p.order(i)),set(p.EVENTS))
if __name__=='__main__':unittest.main()
