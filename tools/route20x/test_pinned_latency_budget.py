"""Negative controls for measured interval accounting."""
import copy,json,unittest
from pathlib import Path
from pinned_latency_budget import analyze
SOURCE=Path(__file__).parent/'results'/'full-literal-prefix-pinned-direct-review-find-first.json'
class PinnedBudgetTest(unittest.TestCase):
    def setUp(self):self.doc=json.loads(SOURCE.read_text())
    def mutation_rejected(self,fn):
        doc=copy.deepcopy(self.doc);fn(doc)
        with self.assertRaises(ValueError):analyze(doc)
    def test_exact(self):
        r=analyze(self.doc)['subgroups']['all']
        self.assertEqual(r['pairs'],8)
        self.assertEqual(r['baseline']['total_ns'],28719280478)
        self.assertEqual(r['candidate']['total_ns'],15145971735)
        self.assertEqual(r['candidate']['review_to_approval_ns'],2853999155)
        self.assertGreater(r['candidate']['review_to_approval_ns'],r['target_20x_ns'])
        self.assertAlmostEqual(r['observed_ratio'],1.89617,places=5)
    def test_controls(self):
        self.mutation_rejected(lambda d:d['build']['arms']['baseline'].__setitem__('apk_sha256','x'))
        self.mutation_rejected(lambda d:d['rows'][0].__setitem__('correct',False))
        self.mutation_rejected(lambda d:d['rows'][0]['external_ui'].__setitem__('review_approved',False))
        self.mutation_rejected(lambda d:d['rows'][0]['external_ui'].__setitem__('review_approval_clock_ns',1))
        self.mutation_rejected(lambda d:d['rows'][0]['external_ui'].__setitem__('submission_to_observation_ns',1))
        self.mutation_rejected(lambda d:d['rows'].append(copy.deepcopy(d['rows'][0])))
        self.mutation_rejected(lambda d:d['rows'].pop(0))
        self.mutation_rejected(lambda d:d['rows'][0].__setitem__('physical_device',True))
        self.mutation_rejected(lambda d:d['rows'][0]['external_ui'].__setitem__('input_form','other'))
if __name__=='__main__':unittest.main()
