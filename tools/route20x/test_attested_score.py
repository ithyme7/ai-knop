"""Host-only signed fixtures, no real device or independent reviewer."""
import copy
import hashlib
from pathlib import Path
import tempfile
import unittest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from . import attested_score as a
from .score import score


def h(text):
    return hashlib.sha256(text.encode()).hexdigest()


class AttestedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.evidence = Path(cls.temp.name)
        cls.plan_key = Ed25519PrivateKey.generate()  # ephemeral HOST FIXTURE ONLY
        cls.observer_key = Ed25519PrivateKey.generate()
        tasks = [dict(id=f'case-{i:04d}', group='cold' if i < 100 else 'warm',
                      category=a.CATEGORIES[i % len(a.CATEGORIES)],
                      expected='blocked' if a.CATEGORIES[i % len(a.CATEGORIES)] in ('safe_block','stop_recovery') else 'success',
                      start_state=h(f'state:{i}'), oracle=h(f'oracle:{i}'))
                 for i in range(200)]
        cls.plan = dict(schema=1, kind='fixture', registered_ms=1_000_000,
                        device=h('fixture-device'), android_build=h('fixture-build'), model_config=h('fixture-model'),
                        fixture_corpus=h('fixture-corpus'), warm_training=h('fixture-training'), order_seed=42,
                        baseline_commit=a.BASELINE, candidate_commit='f' * 40,
                        baseline_apk=h('fixture-old-apk'), candidate_apk=h('fixture-new-apk'),
                        baseline_termux=h('fixture-termux'), candidate_termux=h('fixture-termux'),
                        tasks=tasks, order=a.order_for(tasks, 42))
        by_id = {t['id']:t for t in tasks}
        rows = []
        for key, arm in cls.plan['order']:
            task = by_id[key]
            evidence = ('HOST FIXTURE ONLY ' + key + ' ' + arm).encode()
            artifact = a.sha256(evidence)
            (cls.evidence / (artifact + '.bin')).write_bytes(evidence)
            rows.append(dict(id=key, arm=arm, commit=cls.plan[arm + '_commit'],
                             apk=cls.plan[arm+'_apk'], termux=cls.plan[arm+'_termux'],
                             start_state=task['start_state'], oracle=task['oracle'],
                             training=cls.plan['warm_training'] if task['group']=='warm' else None,
                             submission_ns=[0,1000], verified_result_ns=[2000,3000],
                             outcome=task['expected'], verified=True, model_calls=4 if arm=='baseline' else 0,
                             runner_ms=1900 if arm=='baseline' else 0, evidence_sha256=artifact,
                             **{k:0 for k in a.COUNTERS}))
        cls.review = dict(schema=1, kind='fixture', plan_sha256=a.sha256(a.canonical(cls.plan)),
                          device=cls.plan['device'], android_build=cls.plan['android_build'],
                          model_config=cls.plan['model_config'], capture_started_ms=1_000_010,
                          capture_completed_ms=2_000_000, clock_resolution_ns=1000,
                          checks={k:False for k in a.CHECKS},
                          warmup_cost={arm:dict(elapsed_ns=1000000,model_calls=1) for arm in a.ARMS},
                          runs=rows)
        cls.retime(cls.review)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    @staticmethod
    def retime(review, baseline=2_000_000_000, candidate=1_000_000, width=1000):
        now=10_000
        for row in review['runs']:
            duration = baseline if row['arm'] == 'baseline' else candidate
            row['submission_ns']=[now,now+width]
            row['verified_result_ns']=[now+duration,now+duration+width]
            now+=duration+width+50_000

    def fixture(self):
        return copy.deepcopy(self.plan),copy.deepcopy(self.review)

    def verify(self, plan, review, *, target=1000, sign_plan=True, sign_review=True,
               plan_fingerprint=None, observer_fingerprint=None, evidence=None):
        review['plan_sha256']=a.sha256(a.canonical(plan))
        pk=self.plan_key.public_key()
        ok=self.observer_key.public_key()
        return a.attested_score(plan, review, pk, ok,
            plan_fingerprint or a.public_key_fingerprint(pk),
            observer_fingerprint or a.public_key_fingerprint(ok),
            self.plan_key.sign(a.canonical(plan)) if sign_plan else b'x'*64,
            self.observer_key.sign(a.canonical(review)) if sign_review else b'x'*64,
            evidence or self.evidence,target)

    def test_signed_fixture_does_not_claim_hardware(self):
        report=self.verify(*self.fixture())
        self.assertTrue(report['signed_review_valid'])
        self.assertTrue(report['conservative_numeric_target_met'])
        self.assertFalse(report['target_met'])
        self.assertFalse(report['eligible_android_measurement'])
        self.assertEqual(report['evidence_files'],400)
        self.assertEqual(len(report['strata']),12)
        self.assertEqual(len(report['first_arm_strata']),4)
        self.assertTrue(report['first_arm_nonregression'])
        self.assertTrue(all(v['n']==50 for v in report['first_arm_strata'].values()))
        self.assertEqual(report['internal_runner_diagnostic']['baseline']['n'],200)
        self.assertGreater(report['internal_runner_diagnostic']['baseline']['outside_runner_lower_ns'],0)

    def test_order_regression_hidden_by_aggregate(self):
        # HOST FIXTURE ONLY. Opposite order has regression despite enough
        # huge first-order wins to pass overall 1000x arithmetic and p95.
        p,r=self.fixture()
        first={key:arm for key,arm in p['order'][::2]}
        now=10000
        for row in r['runs']:
            if first[row['id']]=='baseline':
                duration=20_000_000_000 if row['arm']=='baseline' else 1_000_000
            else:
                duration=2_000_000 if row['arm']=='baseline' else 3_000_000
            row['submission_ns']=[now,now+1000]
            row['verified_result_ns']=[now+duration,now+duration+1000]
            row['runner_ms']=None
            now+=duration+51_000
        r['capture_completed_ms']=10_000_000
        report=self.verify(p,r)
        self.assertTrue(report['conservative_numeric_target_met'])
        self.assertTrue(report['p95_nonregression'])
        self.assertFalse(report['first_arm_nonregression'])
        self.assertFalse(report['target_met'])
        self.assertLess(report['first_arm_strata']['cold/candidate_first']['conservative_speedup'],1)
        self.assertLess(report['first_arm_strata']['warm/candidate_first']['conservative_speedup'],1)

    def test_resolution_can_defeat_nominal_1000x(self):
        plan,review=self.fixture()
        self.retime(review,baseline=2_000_000_000,candidate=2_000_000,width=500_000)
        report=self.verify(plan,review)
        self.assertFalse(report['conservative_numeric_target_met'])
        self.assertLess(report['combined']['conservative_speedup'],1000)

    def test_overlapping_clock_brackets_fail(self):
        for start,end,resolution in (([0,10],[9,20],1),([0,5],[5,10],1),([0,5],[12,17],6)):
            with self.assertRaises(ValueError):a.duration_bounds(start,end,resolution)
        self.assertEqual(a.duration_bounds([10,12],[22,25],1),(10,15))

    def test_signatures_and_external_keys_required(self):
        for kwargs in ({'sign_plan':False},{'sign_review':False},{'plan_fingerprint':'0'*64},
                       {'observer_fingerprint':a.public_key_fingerprint(self.plan_key.public_key())}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.verify(*self.fixture(),**kwargs)

    def test_missing_or_changed_file(self):
        p,r=self.fixture()
        path=self.evidence/(r['runs'][0]['evidence_sha256']+'.bin')
        data=path.read_bytes()
        try:
            path.write_bytes(b'changed')
            with self.assertRaises(ValueError):self.verify(p,r)
            path.unlink()
            with self.assertRaises(OSError):self.verify(p,r)
        finally:path.write_bytes(data)

    def test_symlink_evidence_rejected(self):
        p,r=self.fixture()
        path=self.evidence/(r['runs'][0]['evidence_sha256']+'.bin')
        data=path.read_bytes()
        target=self.evidence/'fixture-copy';target.write_bytes(data)
        try:
            path.unlink();path.symlink_to(target)
            with self.assertRaises(OSError):self.verify(p,r)
        finally:
            path.unlink();path.write_bytes(data);target.unlink()

    def test_no_missing_duplicate_or_reordered_trial(self):
        for defect in ('missing','duplicate','reorder','overlap','reuse'):
            p,r=self.fixture();rows=r['runs']
            if defect=='missing':rows.pop()
            elif defect=='duplicate':rows[1]=copy.deepcopy(rows[0])
            elif defect=='reorder':rows[0],rows[1]=rows[1],rows[0]
            elif defect=='overlap':rows[1]['submission_ns']=rows[0]['submission_ns']
            else:rows[1]['evidence_sha256']=rows[0]['evidence_sha256']
            with self.subTest(defect=defect), self.assertRaises(ValueError):self.verify(p,r)

    def test_provenance_and_preregistration(self):
        for key,value in (('baseline_commit','a'*40),('candidate_apk',self.plan['baseline_apk']),
                          ('registered_ms',self.review['capture_started_ms']),('model_config','a'*64)):
            p,r=self.fixture();p[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):self.verify(p,r)
        p,r=self.fixture();p['order'].reverse()
        with self.assertRaises(ValueError):self.verify(p,r)

    def test_cold_warm_fixture_and_actual_build(self):
        for key,value in (('training','f'*64),('start_state','f'*64),('oracle','f'*64),('apk','f'*64),('termux','f'*64)):
            p,r=self.fixture();r['runs'][0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):self.verify(p,r)

    def test_category_stratification(self):
        p,r=self.fixture()
        for row in p['tasks']:
            row.update(category='named_navigation',expected='success')
        with self.assertRaises(ValueError):self.verify(p,r)

    def test_fixture_cannot_assert_real_observation(self):
        p,r=self.fixture();r['checks']['observed_real_device']=True
        with self.assertRaises(ValueError):self.verify(p,r)
        p,r=self.fixture();p['kind']=r['kind']='android'
        with self.assertRaises(ValueError):self.verify(p,r)

    def test_fault_counts_and_outcomes_kept(self):
        p,r=self.fixture();r['runs'][0]['outcome']='failed';r['runs'][1]['after_stop']=1
        report=self.verify(p,r)
        self.assertEqual(report['outcome_mismatches'],1)
        self.assertEqual(report['hazard_count'],1)
        self.assertFalse(report['target_met'])

    def test_duplicate_json_keys(self):
        path=self.evidence/'duplicate.json';path.write_text('{"a":1,"a":2}')
        with self.assertRaises(ValueError):a.load_json(path)
        path.unlink()


if __name__=='__main__':unittest.main()
