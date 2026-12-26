"""Offline instrumentation checks: never launch Codex or invoke a real model."""
from unittest.mock import patch
import unittest
import benchmark_live as bench


class FakeBrain:
    def __init__(self,factory,accelerate=False):
        self.factory=factory
        self.accelerate=accelerate
    def step(self,op,images,cancel):
        return dict(run=op['run'],tick=op['tick'],action='choose',index=2,local=True)
    def close(self):
        pass


class Benchmark(unittest.TestCase):
    def test_failed_decisions_are_not_counted_as_latency_success(self):
        with patch.object(bench.live,'Brain',FakeBrain):
            row=bench.measure(bench.fixtures()[0])
        self.assertFalse(row['pass_'])
        self.assertEqual(len(row['samples']),2)
        self.assertEqual(row['completed'],0)
        summary=bench.summarize([row])
        self.assertIsNone(summary['median_ms'])
        self.assertEqual(summary['passed'],0)
        self.assertEqual(summary['correct_model_steps'],0)

    def test_lookahead_and_elapsed_time_are_reported_for_failed_cases(self):
        class CheckForecast(FakeBrain):
            def step(self,op,images,cancel):
                assert op['ahead'] is self.accelerate
                return super().step(op,images,cancel)
        with patch.object(bench.live,'Brain',CheckForecast):
            for accelerated in (True,False):
                row=bench.measure(bench.fixtures()[0],accelerate=accelerated,ahead=True)
                self.assertEqual(row['ahead'],accelerated)
                self.assertFalse(row['pass_'])
                self.assertGreaterEqual(row['total_ms'],0)

    def test_only_correct_remote_decisions_feed_percentiles(self):
        rows=[dict(pass_=False,attempts=4,completed=3,samples=[
            dict(ms=100,correct=True,local=False),
            dict(ms=200,correct=True,local=False),
            dict(ms=9999,correct=False,local=False),
            dict(ms=1,correct=True,local=True)])]
        result=bench.summarize(rows)
        self.assertEqual(result['median_ms'],150)
        self.assertEqual(result['p95_ms'],200)
        self.assertEqual(result['cold_model_ms'],[100])
        self.assertEqual(result['correct_model_steps'],2)

    def test_fixture_last_steps_require_completion(self):
        for name,goal,apps,rows in bench.fixtures():
            self.assertEqual(rows[-1][1],('done',0),name)
            for view,(action,index) in rows:
                if action=='choose':self.assertLessEqual(index,len(view['options']))


if __name__=='__main__':
    unittest.main()
