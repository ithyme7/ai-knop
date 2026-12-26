import unittest
from learned_routes.scale import run_scale

class ScaleTests(unittest.TestCase):
    def test_lookup_is_identical_at_100000_unrelated_paths(self):
        report=run_scale(count=100000,repeats=100)
        self.assertTrue(report['identical_routes'])
        self.assertEqual(report['rows'],100001)
        self.assertEqual(report['unrelated_transitions'],300000)
        self.assertGreater(report['bytes_on_disk'],0)
        # Do not gate on clock speed: CI noise is not a functional regression.
        for group in ('before','after'):
            self.assertGreaterEqual(report[group]['p95_us'],report[group]['p50_us'])
