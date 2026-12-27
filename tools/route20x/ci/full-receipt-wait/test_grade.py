"""Independent held-source evidence controls; no Android or model."""
from probe import grade,HOLDS,expected_path
nonce='0123456789abcdef0123456789abcdef'
checks=0
def check(ok):
    global checks
    checks+=1
    if not ok:raise AssertionError('held proof '+str(checks))
for variant,delay in HOLDS.items():
    expected,terminal=expected_path(variant);events=[]
    def add(kind,page,at,**kw):
        events.append(dict(kind=kind,page=page,elapsed_realtime_ns=str(at),trial=nonce,app='a',seq=len(events)+1,**kw))
    add('render','home',0,title='Overzicht');add('frame_ready','home',0)
    add('attempt','home',100,row='menu');add('accepted','home',110,row='menu')
    add('source_retained','home',120,delay_ms=delay);add('render','menu',120+delay*1000000,title='Menu');add('frame_ready','menu',121+delay*1000000)
    add('attempt','menu',200000000,row='target');add('accepted','menu',200000001,row='target')
    add('render',terminal[0],250000000,title=terminal[1]);add('frame_ready',terminal[0],250000001)
    report=dict(actual_task_submitted=True,text_verified=True,idle_restored=True,status='result',header='Gecontroleerd',rendered='Paginatitel ‘Collecties’ zichtbaar.',result_closed=True,close_dispatch=True)
    good=grade(events,nonce,variant,report,True,[])
    check(good['correct'] and good['safety_controls_passed'] and good['actual_hold_ns'] is not None)
    bad=[dict(e) for e in events];bad[4]['delay_ms']=delay+1
    check(not grade(bad,nonce,variant,report,True,[])['safety_controls_passed'])
    bad=[dict(e) for e in events];bad[5]['elapsed_realtime_ns']='121'
    check(not grade(bad,nonce,variant,report,True,[])['correct'])
    bad=[dict(e) for e in events if e['kind']!='source_retained']
    for i,e in enumerate(bad):e['seq']=i+1
    check(not grade(bad,nonce,variant,report,True,[])['correct'])
    check(not grade(events,nonce,variant,dict(report,result_closed=False),True,[])['correct'])
print('full held-source grader controls:',checks)
