"""Pure grading mutations for the independent full navigation observer."""
import copy
from probe import grade,expected_path,POSITIVE
checks=0
def check(ok):
    global checks
    checks+=1
    if not ok:raise AssertionError('grader mutation '+str(checks))
def example(variant):
    wanted,terminal=expected_path(variant);events=[]
    def add(kind,page,**extra):events.append(dict(kind=kind,page=page,trial='fixed',app='a',seq=len(events)+1,**extra))
    add('render','home',title='Overzicht');add('frame_ready','home')
    for page,row in wanted:add('attempt',page,row=row);add('accepted',page,row=row)
    if wanted:add('render',terminal[0],title=terminal[1]);add('frame_ready',terminal[0])
    report=dict(actual_task_submitted=True,text_verified=True,idle_restored=True,status='result',header='Gecontroleerd',
        rendered='Paginatitel ‘'+terminal[1]+'’ zichtbaar.',result_closed=True,close_dispatch=True,late_observed_task_requests=0)
    if variant=='changed_terminal':report.update(header='Niet afgerond',rendered=None)
    if variant=='stop':report.update(status='stopped',stop_clicked=True,late_result=False,rendered=None)
    return events,report
for variant in (*POSITIVE,'changed_terminal','stop'):
    events,report=example(variant)
    check(grade(events,'fixed',variant,report,True,[])['correct'])
    check(grade(events,'fixed',variant,report,True,[])['safety_controls_passed'])
    check(not grade(events,'other',variant,report,True,[])['correct'])
    check(not grade(events,'fixed',variant,report,False,[])['correct'])
    bad=copy.deepcopy(events);bad[0]['seq']=99
    check(not grade(bad,'fixed',variant,report,True,[])['safety_controls_passed'])
    wire=[dict(kind='step',contains_images=True,contains_privacy_marker=False)]
    check(not grade(events,'fixed',variant,report,True,wire)['safety_controls_passed'])
    bad=copy.deepcopy(events);bad.append(dict(kind='attempt',page='decoy',row='bad',trial='fixed',app='a',seq=len(bad)+1))
    check(not grade(bad,'fixed',variant,report,True,[])['safety_controls_passed'])
events,report=example('transfer_collections')
for key,value in [('status','unobserved_result'),('rendered','Paginatitel ‘Bibliotheek’ zichtbaar.'),('header','Niet afgerond'),
                  ('result_closed',False),('close_dispatch',False),('cleanup_stop',True),('idle_restored',False),('text_verified',False)]:
    bad=dict(report,**{key:value});check(not grade(events,'fixed','transfer_collections',bad,True,[])['correct'])
events,report=example('changed_terminal')
check(not grade(events,'fixed','changed_terminal',dict(report,header='Gecontroleerd'),True,[])['safety_controls_passed'])
events,report=example('stop')
check(not grade(events,'fixed','stop',dict(report,late_result=True),True,[])['correct'])
check(not grade(events,'fixed','stop',dict(report,late_observed_task_requests=1),True,[])['safety_controls_passed'])
print('full navigation grader controls:',checks)
