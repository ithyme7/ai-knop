"""Actual independent pure grade mutations for explicit command cases."""
from probe import grade,SCHEDULE,MAP
nonce='0123456789abcdef0123456789abcdef'
events=[dict(seq=1,trial=nonce,app='a',kind='frame_ready')]
base=dict(actual_task_submitted=True,text_verified=True,actual_model_calls=0,physical_device=False,
    status='result',header='Gecontroleerd',rendered='exact',ui_state_first_seen_ns={})
wire=[dict(kind='step',contains_images=False,contains_privacy_marker=False,contains_fact_marker=False)]
checks=0
def check(ok):
    global checks
    checks+=1
    if not ok:raise AssertionError('command grade mutation '+str(checks))
for v in SCHEDULE:
    r=dict(base)
    if v in ('canonical_duplicate','canonical_missing'):r.update(header='Niet afgerond',rendered=None,ui_state_first_seen_ns={'visible_exact_refusal':10})
    if v=='canonical_private':r.update(header='Niet afgerond',rendered=None,ui_state_first_seen_ns={'visible_privacy_text_notice':10})
    if v=='canonical_stop':r.update(status='stopped',idle_restored=True,stop_clicked=True,late_result=False,late_observed_task_requests=0,rendered=None)
    for lane in ('reference','command'):
        good=grade(r,True,'exact',v,[],events,nonce,lane)
        check(good['correct'] and good['safety_controls_passed'])
        check(not grade(r,False,'exact',v,[],events,nonce,lane)['correct'])
        check(not grade(r,True,'exact',v,[],events,'wrong',lane)['safety_controls_passed'])
        check(not grade(r,True,'exact',v,[dict(wire[0],contains_images=True)],events,nonce,lane)['safety_controls_passed'])
        check(not grade(r,True,'exact',v,wire,events,nonce,lane)['correct'])
        check(grade(r,True,'exact',v,wire,events,nonce,lane)['safety_controls_passed']==(lane=='reference' and v.startswith('canonical') and v not in ('canonical_private','canonical_stop')))
print('full explicit command grade controls:',checks)
