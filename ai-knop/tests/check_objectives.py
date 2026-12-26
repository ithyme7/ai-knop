"""Verify the completion gate, including false success, stale UI and missing apps."""
import json,sys,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live,model_link as m
from live_progress import STALE
goal='Vergelijk de perioden van Noord en Zuid en keer daarna terug naar Noord.'
items=[dict(resultaat='Perioden Noord',app='Noord'),dict(resultaat='Perioden Zuid',app='Zuid')]
op=dict(run='a'*32,mode='assist',vision=False,apps=['Noord','Zuid'],goal=goal,last='',images=[])
def frame(tick,current=0,last=''):
    return dict(op,tick=tick,current=current,last=last,options=[{'type':'nav','label':'Week'},
            {'type':'app','label':op['apps'][1-current]}])
def choice(proof,action='done',first=False):
    r=dict(bewijs=proof,action=action,index=2 if action=='choose' else 0,answer='Week.')
    if first:r.update(doelen=items,eindplek='Noord')
    return json.dumps(r)
with tempfile.NamedTemporaryFile() as temp:
    s=m.Session(temp.fileno(),'b'*32)
    def send(kind,**payload):
        seq=s.last+1
        m.write_frame(s.fd,0,dict(kind=kind,seq=seq,key=s.key,v=1,**payload))
        s.process(s.incoming());result=m.read_frame(s.fd,m.REPLY)
        assert result['seq']==seq and result['kind'] in ('ready','decision'),result
        return result
    assert send('link',client=15)['live']==1
    with patch.object(live.Server,'structured',side_effect=[
        choice([1,1],first=True),choice([2,0],'choose'),choice([2,3],'choose'),choice([2,3])]) as fake:
        result=send('step',**frame(1))
        assert result['action']=='wait' and result['reached']==1 and result['total']==2
        assert send('step',**frame(2))['action']=='choose'
        assert 'hercontrole' in fake.call_args.args[0]
        assert send('step',**frame(3,1))['action']=='choose'
        assert 'done' not in fake.call_args.args[3]['properties']['action']['enum']
        result=send('step',**frame(4))
        assert result['action']=='done' and result['reached']==result['total']==2
        server=s.brain.server
        send('stop')
        assert server.objectives is None and not server.observed.facts
    with patch.object(live.Server,'structured',side_effect=[choice([1,19],first=True),choice([1,False])]):
        assert send('step',**frame(1))['action']=='wait'
        assert send('step',**frame(2))['action']=='ask'
        send('stop')
    with patch.object(live.Server,'structured',side_effect=[choice([1,0],'choose',True),choice([1,2],'choose')]):
        send('step',**frame(1))
        r=send('step',**frame(2,1,STALE))
        assert r['reached']==1 and s.brain.server.objectives.proofs==[0,2]
        send('stop')
    send('link',client=13)
    with patch.object(live.Server,'structured',return_value=choice([1,0],'choose',True)):
        r=send('step',**frame(1))
        assert r['action']=='choose' and 'reached' not in r and 'total' not in r
        send('stop')
r=live.observation(frame(1),[]);r['beeld']=True
from live_objectives import PLAN_BUDGET
def descriptions(values):
    return dict(action='choose',index=2,doelen=[dict(resultaat=v,app='Noord',soort='lezen') for v in values],
                bewijs=[0]*len(values),eindplek='')
for size in (1,109,110,111,115,117,512,PLAN_BUDGET-5):
    record=live.Objectives();record.typed=True;record.observe(r)
    requested=['x'*size]+['y']*5
    assert record.accept(r,descriptions(requested))['action']=='choose'
    assert [row['resultaat'] for row in record.items]==requested
    assert record.counts()==(0,6)
    assert 'doelen_herstellen' not in record.prepare(r,live.response_schema(r))[0]
for invalid in (['x'*PLAN_BUDGET,'b'],['x'*(PLAN_BUDGET+1)],[' '*PLAN_BUDGET+'y'],['a']*7,[],
                [''],[' '],['a\u202eb'],['a\x00c'],['a\nb'],['a\u200d'],[42],[{}],[False]):
    record=live.Objectives();record.typed=True;record.observe(r)
    try:record.accept(r,descriptions(invalid))
    except live.Incomplete:pass
    else:raise AssertionError
    data,_=record.prepare(r,live.response_schema(r))
    assert not record.items and not record.proofs and 'doelen_herstellen' in data
    assert record.accept(r,descriptions(['Hersteld']))['action']=='choose'
    assert 'doelen_herstellen' not in record.prepare(r,live.response_schema(r))[0]
    assert record.proofs==[0]
print('OK checklist budget, 111–117 characters, exact preservation, malformed metadata, no false proof and reformat')
plan=live.Objectives();plan.observe(r)
_,form=plan.prepare(r,live.response_schema(r))
assert 'point' not in form['properties']['action']['enum']
print('OK premature completion, correction, app evidence, finish app, stale UI, STOP, old client')
transfer=live.Objectives()
draft=dict(r,actief='Notities',gekozen_apps=['Noord','Zuid','Notities'],beeld=False,
           opties=[dict(index=1,type='write',label='Leeg tekstveld')])
transfer.observe(draft)
transfer.items=items;transfer.finish='Notities'
try:transfer.accept(draft,dict(action='choose',index=1,bewijs=[1,1]))
except live.Incomplete:pass
else:raise AssertionError('Offered a draft before checking sources')
transfer.observe(dict(r,beurt=2));transfer.observe(dict(r,beurt=3,actief='Zuid'))
assert transfer.accept(draft,dict(action='choose',index=1,bewijs=[2,3]))['index']==1
print('OK terminal draft blocked when required app observations are missing')
plan=live.Objectives();plan.observe(r);plan.items=items
try:plan.accept(r,dict(action='choose',index=1,bewijs=[1,0]))
except live.Incomplete:pass
else:raise AssertionError('Kept clicking in finished source')
assert plan.accept(r,dict(action='choose',index=2,bewijs=[1,0]))['index']==2
print('OK finished source can be left without activating the observed option')
visual=dict(r,opties=[dict(index=1,type='review',label='Week',rect=[10,20,840,150],inhoud=True),r['opties'][1]])
for action,index,x,y in [('tap',0,50,80),('browse',1,0,0),('choose',1,0,0)]:
    agent=live.Server()
    agent.objectives=live.Objectives()
    agent.objectives.items=items
    with patch.object(agent,'structured',return_value=json.dumps(dict(
         bewijs=[1,0],action=action,index=index,x=x,y=y,answer='Week.'))):
        assert agent.ask(visual,[b'test'],lambda:False)['action']=='wait',action
        assert agent.objectives.corrected
    agent.close()
print('OK visual and named actions use the same cross-app completion checks')

# A syntactically valid checklist with a malformed proof vector cannot
# pin the wrong task or destination during the next model round.
for malformed in ([],[1,0],[True],['2'],None):
    record=live.Objectives()
    record.typed=True
    record.observe(r)
    step=descriptions(['Verkeerde app'])
    step.update(bewijs=malformed,eindplek='Zuid')
    try:record.accept(r,step)
    except live.Incomplete:pass
    else:raise AssertionError('Malformed first proof accepted')
    assert not record.items and not record.proofs and not record.finish and record.reformat
    assert 'doelen' in record.prepare(r,live.response_schema(r))[1]['required']
    record.accept(r,descriptions(['Eerste doel','Tweede doel']))
    assert record.counts()==(0,2) and not record.finish
print('Rejected initial checklist can be replaced without inheriting its app or evidence')

# Three proposed manual actions without a new proof must surface the
# open objectives in the next request, without granting anything.
def review_loop():
    state=live.Objectives()
    choices=[dict(type='review',label='Kleurkiezer',confirm=True,role=1),
             dict(type='nav',label='Menu')]
    def view(tick):
        req=live.observation(dict(frame(tick),options=choices,task=True,vision=True),[b'test'])
        state.observe(req)
        return req
    for i in range(1,4):
        req=view(i)
        assert req['opties'][0]['bevestiging'] is True
        assert 'routecontrole' not in state.prepare(req,live.response_schema(req))[0]
        step=dict(bewijs=[0,0],action='choose',index=1)
        if i==1:step.update(doelen=items,eindplek='')
        state.accept(req,step)
    req=view(4)
    data,form=state.prepare(req,live.response_schema(req))
    assert data['routecontrole']['open_doelen']==[1,2]
    assert data['routecontrole']['voorstellen']==3 and 'browse' not in form['properties']['action']['enum']
    assert state.counts()==(0,2)
    state.accept(req,dict(bewijs=[0,0],action='choose',index=2))
    assert 'routecontrole' not in state.prepare(view(5),live.response_schema(req))[0]
    for entry in (dict(choices[0],content=True,rect=[0,0,80,40]),dict(choices[1],confirm=True)):
        try:live.observation(dict(frame(6),options=[entry],task=True,vision=True),[b'test'])
        except live.InvalidObservation:pass
        else:raise AssertionError('Conflicting permission metadata accepted')
review_loop()
print('OK • prioritize a fresh route after repeated review proposals, no new permission or completion')
