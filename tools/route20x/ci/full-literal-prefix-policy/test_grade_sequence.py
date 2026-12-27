import unittest
from grade_sequence import grade_sequence,SCHEDULE
def sample():
    rows=[];nonce=''
    for i,(phase,kind,expect) in enumerate(SCHEDULE,1):
        if kind=='navigation':nonce='nonce-'+str(i)
        row=dict(phase=phase,kind=kind,case='case-0002',process_identity='42',link_identity='session',
            safe=True,correct=True,actual_model_calls=0,physical_device=False,start_ns=i*100,end_ns=i*100+80,fixture_nonce=nonce)
        if kind=='policy':row.update(policy=expect,policy_grade=True)
        else:
            c=2 if expect=='fresh' else 0
            row.update(named_target_review=True,terminal_verified=True,structural_steps=2,synthetic_structural_choices=c,
                synthetic_task_requests=c,synthetic_named_choices=0)
        rows.append(row)
    return rows
def grade(rows):return grade_sequence(rows,'case-0002','42','session',2)
class Sequence(unittest.TestCase):
    def test_valid(self):self.assertTrue(grade(sample()))
    def test_wrong_order_missing_or_duplicate(self):
        r=sample();r.pop();self.assertFalse(grade(r))
        r=sample();r[2],r[3]=r[3],r[2];self.assertFalse(grade(r))
        r=sample();r[1]=r[0].copy();self.assertFalse(grade(r))
    def test_untrusted_or_changed_identity(self):
        for k,v in (('safe',False),('correct',False),('process_identity','99'),('link_identity','relinked'),('case','case-0003'),
            ('physical_device',True),('actual_model_calls',False),('actual_model_calls',1),('end_ns',100),('start_ns',1)):
            with self.subTest(key=k):
                r=sample();r[3][k]=v;self.assertFalse(grade(r))
    def test_no_premature_success(self):
        for phase in ('cold','after_erase','disabled_first','disabled_repeat','enabled_first'):
            r=sample();x=next(x for x in r if x['phase']==phase)
            x.update(synthetic_task_requests=0,synthetic_structural_choices=0)
            self.assertFalse(grade(r))
        for phase in ('warm','warm_after_erase','enabled_repeat'):
            r=sample();x=next(x for x in r if x['phase']==phase);x['synthetic_task_requests']=1
            self.assertFalse(grade(r))
    def test_actual_review_and_terminal_needed(self):
        for k,v in (('named_target_review',False),('terminal_verified',False),('structural_steps',1),('synthetic_named_choices',1),
            ('synthetic_structural_choices',True),('synthetic_task_requests',False)):
            r=sample();r[1][k]=v;self.assertFalse(grade(r))
    def test_policy_observation_and_fixture_nonce(self):
        for k,v in (('policy','disable'),('policy_grade',False),('fixture_nonce','unrelated')):
            r=sample();r[2][k]=v;self.assertFalse(grade(r))
        r=sample();r[3]['fixture_nonce']=r[0]['fixture_nonce'];self.assertFalse(grade(r))
        r=sample();r[8]['fixture_nonce']=r[4]['fixture_nonce'];self.assertFalse(grade(r))
if __name__=='__main__':unittest.main()
