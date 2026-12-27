"""Pure independent grading mutations, no Android or model."""
import copy
from probe import receipt_profile,grade,expected_path,VARIANTS,HOLDS
origin=10_000_000_000
checks=0
def check(ok):
    global checks
    checks+=1
    if not ok:raise AssertionError('receipt profile control '+str(checks))
def make(variant):
    wanted,terminal=expected_path(variant);rows=[]
    def add(kind,page,at,**kw):
        rows.append(dict(kind=kind,page=page,seq=len(rows)+1,trial='fixed',app='a',
            elapsed_realtime_ns=str(origin+at),**kw))
    add('render','home',0,title='Overzicht');add('frame_ready','home',0)
    add('attempt','home',100_000_000,row='menu');add('accepted','home',100_000_001,row='menu')
    if variant in HOLDS:add('source_retained','home',100_000_002,delay_ms=HOLDS[variant])
    add('render','menu',300_000_000,title='Menu');add('frame_ready','menu',301_000_000)
    if len(wanted)>1:
        for i,(page,row) in enumerate(wanted[1:]):
            add('attempt',page,310_000_000+i*10_000_000,row=row)
            add('accepted',page,310_000_001+i*10_000_000,row=row)
        add('render',terminal[0],350_000_000,title=terminal[1]);add('frame_ready',terminal[0],351_000_000)
    return rows
audit=dict(origin_elapsed_realtime_ns=origin,proof_trace=[
    dict(kind='route_receipt',after_submission_ns=101_000_000,a=1,b=0,c=0),
    dict(kind='route_receipt_wait',after_submission_ns=130_000_000,a=100,b=29,c=0)],
    stop_after_submission_ns=150_000_000)
for v in VARIANTS:
    journal=make(v);check(grade(journal,'fixed',v)['correct_path'])
    profile=receipt_profile(audit,journal,v,'wait');check(profile['controls_ok'])
    check(profile['held_source_observed']==(v in HOLDS))
    check(profile['waits'][0]['before_independent_redraw']==(v in HOLDS))
    check(profile['actual_stop_during_scheduled_wait']==(v=='stop_hold'))
    check(not receipt_profile(audit,journal,v,'strict')['controls_ok'])
    bad=copy.deepcopy(journal);bad.append(dict(kind='attempt',page='decoy',row='bad',seq=len(bad)+1,trial='fixed',app='a'))
    check(not grade(bad,'fixed',v)['correct_path'])
journal=make('stop_hold')
for key,value in [('a',0),('a',101),('b',241),('after_submission_ns',1)]:
    bad=copy.deepcopy(audit);bad['proof_trace'][1][key]=value
    check(not receipt_profile(bad,journal,'stop_hold','wait')['controls_ok'])
bad=copy.deepcopy(audit);bad['proof_trace'].append(dict(bad['proof_trace'][1],after_submission_ns=131_000_000))
check(not receipt_profile(bad,journal,'stop_hold','wait')['controls_ok'])
bad=copy.deepcopy(audit);bad['proof_trace']=bad['proof_trace'][1:]
check(not receipt_profile(bad,journal,'stop_hold','wait')['controls_ok'])
bad=copy.deepcopy(audit);bad['stop_after_submission_ns']=240_000_000
check(not receipt_profile(bad,journal,'stop_hold','wait')['actual_stop_during_scheduled_wait'])
bad=copy.deepcopy(journal);next(e for e in bad if e['kind']=='source_retained')['delay_ms']=1
check(not receipt_profile(audit,bad,'stop_hold','wait')['controls_ok'])
print('native receipt independent grader controls:',checks)
