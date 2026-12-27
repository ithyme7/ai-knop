import unittest
from grade_intervals import review_intervals
class Clock(unittest.TestCase):
    def test_examples(self):
        r=dict(submission_clock_ns=10,submission_to_observation_ns=90,review_seen=True,review_approved=True,review_observed_clock_ns=40,review_approval_clock_ns=50)
        def event(kind,row,t):return dict(kind=kind,row=row,elapsed_realtime_ns=str(t))
        j=[event('accepted','home',25),event('attempt','target',60),event('accepted','target',62)]
        self.assertEqual(review_intervals(j,r),dict(anchor_to_review_ns=15,submission_to_review_ns=30,review_to_observed_approval_ns=10,observed_approval_to_end_ns=50,structural_count=1))
        self.assertEqual(review_intervals(j[1:],r)['anchor_to_review_ns'],30)
        for key,value in [('review_approved',False),('review_seen',False),('review_observed_clock_ns',9),('review_approval_clock_ns',101),('review_approval_clock_ns',61),('submission_to_observation_ns',0)]:
            self.assertIsNone(review_intervals(j,dict(r,**{key:value})))
        for bad in ([event('attempt','target',60),event('accepted','home',41)],[event('accepted','home',8),*j[1:]],j+j[1:],[event('accepted','home',25)]):
            self.assertIsNone(review_intervals(bad,r))
if __name__=='__main__':unittest.main()
