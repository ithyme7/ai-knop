import unittest
from trace_route import trace
class TraceTest(unittest.TestCase):
    def test_closed_window(self):
        raw='''--------- beginning of main
I/RouteStateDiag( 321): RS 90 memory_begin
I/RouteStateDiag( 321): RS 120 memory_initial_replay
I/RouteStateDiag( 321): RS 140 memory_offer
I/RouteStateDiag( 321): RS 101 memory_published
I/RouteStateDiag( 321): RS 150 terminal_verified_without_replacement
'''
        self.assertEqual(trace(raw,321,100,140),[dict(elapsed_ns=101,category='memory_published'),dict(elapsed_ns=120,category='memory_initial_replay'),dict(elapsed_ns=140,category='memory_offer')])
    def test_unknown_and_wrong_pid(self):
        for line in ('I/RouteStateDiag( 999): RS 120 memory_begin','I/RouteStateDiag( 321): RS 120 bad_payload','I/RouteStateDiag( 321): RS 120 memory_begin user text'):
            with self.assertRaises(ValueError):trace(line,321,100,140)
    def test_bad_window(self):
        for lo,hi in ((0,1),(3,2),(True,1)):
            with self.assertRaises(ValueError):trace('',321,lo,hi)
    def test_cap(self):
        raw='I/RouteStateDiag( 321): RS 120 memory_begin\n'*4097
        with self.assertRaises(ValueError):trace(raw,321,100,140)
if __name__=='__main__':unittest.main()
