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
