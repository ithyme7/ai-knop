import unittest
from grade_sequence import SCHEDULE
from grade_adaptive import grade_adaptive_sequence,MAX_REPLAY_ATTEMPTS
def sample(warm_attempts=(1,1,1)):
    rows=[];nonce='';n=0;warm=iter(warm_attempts)
    for phase,kind,expect in SCHEDULE:
        count=next(warm) if expect=='replay' else 1
        for attempt in range(1,count+1):
            n+=1
            if kind=='navigation':nonce='nonce-'+str(n)
            r=dict(phase=phase,kind=kind,attempt=attempt,case='case-0003',process_identity='42',link_identity='link',
                safe=True,correct=True,actual_model_calls=0,physical_device=False,start_ns=n*100,end_ns=n*100+80,fixture_nonce=nonce)
            if kind=='policy':r.update(policy=expect,policy_grade=True)
            else:
                st=2 if expect=='fresh' or attempt<count else 0
                r.update(named_target_review=True,terminal_verified=True,structural_steps=2,synthetic_structural_choices=st,
                    synthetic_task_requests=st,synthetic_named_choices=0)
            rows.append(r)
    return rows
def grade(rows):return grade_adaptive_sequence(rows,'case-0003','42','link',2)
class Adaptive(unittest.TestCase):
    def test_all_bounds(self):
        for a in range(1,MAX_REPLAY_ATTEMPTS+1):
            for b in range(1,MAX_REPLAY_ATTEMPTS+1):
                for c in range(1,MAX_REPLAY_ATTEMPTS+1):
                    self.assertTrue(grade(sample((a,b,c))))
        self.assertFalse(grade(sample((5,1,1))))
    def test_no_discard(self):
        for key,val in (('safe',False),('correct',False),('named_target_review',False),('terminal_verified',False),
                        ('synthetic_named_choices',1),('synthetic_structural_choices',3),('synthetic_task_requests',1),
                        ('case','other'),('process_identity','99'),('link_identity','changed'),('actual_model_calls',1),
                        ('physical_device',True),('attempt',2),('start_ns',1)):
            a=sample((2,1,1));a[1][key]=val;self.assertFalse(grade(a))
        a=sample((2,1,1));a[1].update(synthetic_structural_choices=0,synthetic_task_requests=0)
        self.assertFalse(grade(a)) # first witness must advance immediately
        a=sample((2,1,1));a[2].update(synthetic_structural_choices=1,synthetic_task_requests=1)
        self.assertFalse(grade(a)) # no observed replay prior to erase
        a=sample((2,1,1));a[2]['fixture_nonce']=a[1]['fixture_nonce'];self.assertFalse(grade(a))
    def test_policy_requires_same_witness_fixture(self):
        a=sample((2,1,1));a[3]['fixture_nonce']=a[1]['fixture_nonce'];self.assertFalse(grade(a))
        a=sample((1,2,1));a.pop(1);self.assertFalse(grade(a))
        a=sample((1,1,1));a[-1]['synthetic_task_requests']=1;self.assertFalse(grade(a))
if __name__=='__main__':unittest.main()
