import unittest
from adaptive_routes.scale import scale

class ScaleTests(unittest.TestCase):
    def test_100000_unrelated_segments_preserve_lookup_and_primary_key_search(self):
        report=scale(count=100000,repeats=50)
        self.assertTrue(report['identical']);self.assertTrue(report['primary_key_search'])
        self.assertGreater(report['rows'],100000);self.assertGreaterEqual(report['unrelated_transitions'],200000)
        self.assertGreater(report['bytes'],0)
        for phase in ('before','after'):self.assertGreaterEqual(report[phase]['p95_us'],report[phase]['p50_us'])
