"""Cross-feature tests through actual Session, Brain, Server and JSON-RPC pipe.

All decisions and screens are scripted synthetic fixtures, not model or device
measurements. The subprocess refuses any tool other than android_step.
"""
import argparse
import copy
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

from check_evidence_wire import Receiver
from check_long_chain import PATH, BASE, frame, nav

PROGRAM=r'''
import json,sys
log_path,fixture,path_json=sys.argv[1:]
path=json.loads(path_json)
scope=dict(threadId='fixture',turnId='turn-1')
pending=None
counter=0
properties=None
def send(x):print(json.dumps(x,ensure_ascii=False),flush=True)
def item(method,**data):send(dict(method=method,params=dict(scope,item=data)))
def respond(x,result):send(dict(id=x['id'],result=result))
def observe(obs):
    global counter,pending
    counter+=1
    tick=obs['beurt']
    assert 1<=tick<=len(path)+1
    proof=obs['resultaatcontrole'].get('bewijs',[])
    args=dict(beurt=tick,answer='Thema' if tick>len(path) else 'Ik controleer de pagina.',
        doelen=[],bewijs=proof,eindplek='',x=0,y=0)
    if tick>len(path):
        args.update(action='done',blokkade='',bewijs=[999 if fixture=='bad-proof' else tick])
        item('item/completed',type='agentMessage',text=json.dumps(args))
        send(dict(method='turn/completed',params=dict(scope,turn=dict(id=scope['turnId'],status='completed'))))
        return
    if not obs['resultaatcontrole']['doelen']:
        args.update(doelen=[dict(app='Atlas',resultaat='Lees categorie',soort='lezen')],bewijs=[0])
    args.update(action='choose',index=next(x['index'] for x in obs['opties'] if x['label']==path[tick-1]),value='',na_openen='')
    if 'vooruit' in properties:
        offer=obs.get('vooruit_instructie','')
        horizon=6 if offer.startswith('LANGE VOORUIT-INSTRUCTIE:') else 2
        if (fixture=='uninvited' and tick==1) or (fixture=='downgrade-uninvited' and tick==4):horizon=6
        if fixture in ('wrong-extra','downgrade-uninvited') and tick==1 and horizon==6:
            forecast=list(path[tick:tick+horizon]);forecast[2]='Informatie'
        else:forecast=path[tick:tick+horizon]
        args['vooruit']=[dict(label=k,marker='Help') for k in forecast] if offer else []
    assert set(args)==set(properties), (set(args),set(properties))
    if fixture=='compact' and tick==1:item('item/completed',type='contextCompaction')
    nonce='call-'+str(counter)
    pending=(1000+counter,nonce)
    item('item/started',type='dynamicToolCall',tool='android_step',id=nonce)
    send(dict(id=pending[0],method='item/tool/call',params=dict(scope,tool='android_step',callId=nonce,arguments=args)))
with open(log_path,'a',buffering=1) as log:
    for line in sys.stdin:
        x=json.loads(line);log.write(json.dumps(x,ensure_ascii=False)+'\n')
        method=x.get('method');p=x.get('params',{})
        if method=='initialize':respond(x,{})
        elif method=='initialized':assert p=={}
        elif method=='model/list':
            assert p=={'limit':80}
            respond(x,dict(data=[dict(id='gpt-6.1-terra',inputModalities=['text','image'])]))
        elif method=='thread/start':
            assert p['ephemeral'] is True and p['environments']==[] and p['selectedCapabilityRoots']==[]
            assert p['isolatedDynamicTools'] is True
            assert len(p['dynamicTools'])==1 and p['dynamicTools'][0]['name']=='android_step'
            properties=p['dynamicTools'][0]['inputSchema']['properties']
            respond(x,dict(thread=dict(id=scope['threadId'],ephemeral=True),
                sandbox=dict(type='readOnly'),model=p.get('model','default')))
        elif method=='turn/start':
            assert p['threadId']==scope['threadId'] and pending is None
            respond(x,dict(turn=dict(id=scope['turnId'])))
            observe(json.loads(p['input'][0]['text']))
        elif method is None and pending and x['id']==pending[0] and 'result' in x:
            item('item/completed',type='dynamicToolCall',tool='android_step',id=pending[1])
            pending=None
            observe(json.loads(x['result']['contentItems'][0]['text']))
        else:raise AssertionError(('unexpected message',x))
'''


CASES=('stable','marker-change','wrong-extra','window-change','compact','bad-proof','stop','uninvited','two-app-scope','downgrade-uninvited')


def replay(root, flags, case):
    path=PATH[:6]+PATH[7:]  # Only structural labels supported by verified routes.
    flags=tuple(flags)
    brain_records=[];children=[];logs=[]
    with tempfile.TemporaryDirectory() as d:
        fd=os.open(str(Path(d)/'slot'),os.O_RDWR|os.O_CREAT,0o600)
        cfg={}
        if flags:
            from route_experiment import ExperimentOptions
            cfg['experiment']=ExperimentOptions(*flags)
        session=link.Session(fd,'d'*32,prewarm=True,**cfg)
        session.connected=True;session.client=61
        class TracePhone(live.PhoneServer):
            def structured(self,req,images,cancel,schema,effort='low'):
                brain_records.append(copy.deepcopy(req))
                return super().structured(req,images,cancel,schema,effort)
        session.brain.factory=TracePhone

        def launch(server):
            f=str(Path(d)/('proc-'+str(len(children))+'.jsonl'))
            logs.append(Path(f))
            server.p=subprocess.Popen([sys.executable,'-u','-c',PROGRAM,f,case,json.dumps(path)],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0,start_new_session=True)
            os.set_blocking(server.p.stdin.fileno(),False)
            children.append(server.p)

        def messages():
            return [json.loads(row) for f in logs if f.exists() for row in f.read_text().splitlines()]

        events=[]
        try:
            with patch.object(live.Server,'launch',launch):
                os.pwrite(fd,b'\x05',30721)
                session.phase=5;session.prepare_idle(True)
                end=time.monotonic()+3
                warm_enabled=bool(flags and flags[2])
                expected=['initialize','initialized','model/list'] if warm_enabled else ['initialize']
                while [m['method'] for m in messages()]!=expected or (warm_enabled and session.warm.stage!='ready'):
                    assert time.monotonic()<end,('preparation timeout',flags,case,messages())
                    session.prepare_idle(False);time.sleep(.001)
                preflight=messages()
                assert all(x['method'] in ('initialize','initialized','model/list') for x in preflight)
                base=dict(BASE)
                if case=='compact':
                    base['fullBrief']=True
                    base['goal']+=' '+('Onthoud de oorspronkelijke vraag. '*45)+' Alleen lezen.'
                if case=='two-app-scope':base['apps']=['Atlas','Podium']
                for tick in range(1,len(path)+2):
                    opts=frame(path,tick)
                    if tick==4 and case=='marker-change':opts['options']=[nav(path[tick-1]),nav('Info')]
                    if tick==4 and case in ('wrong-extra','downgrade-uninvited'):opts['options'].insert(0,nav('Informatie'))
                    op=dict(base,tick=tick,**opts)
                    if case=='window-change' and tick>=4:op['lookaheadWindow']=18
                    if case=='uninvited':op.update(long_forecast=True,evidence_delta=True,warm_preflight=True)
                    old=session.brain.server
                    if case=='stop' and tick==5:
                        assert old is not None
                        ledger=getattr(old.tools,'evidence_ledger',None)
                        count_before=len(messages())
                        result=session.brain.step(op,[],lambda:True)
                        assert result is None and session.brain.server is None and old.ahead is None
                        if ledger is not None:assert not ledger.known and ledger.ack_tick is None
                        assert len(messages())==count_before and all(p.poll() is not None for p in children)
                        events.append(dict(tick=tick,action='stopped'))
                        break
                    result=session.brain.step(op,[],lambda:False)
                    assert result is not None,(case,flags,tick)
                    events.append(result)
                    if tick<=len(path):
                        index=next(i+1 for i,o in enumerate(opts['options']) if o['label']==path[tick-1])
                        assert result['action']=='choose' and result['index']==index,(case,flags,tick,result)
                    elif case=='bad-proof':assert result['action']!='done',result
                    else:assert result['action']=='done' and result['answer'].rstrip('.')=='Thema',(case,flags,tick,result)
                records=messages()
        finally:
            session.discard_preparation();session.brain.close();session.writer.close();os.close(fd)
            assert all(p.poll() is not None for p in children)
    payloads=[]
    for req in records:
        if req.get('method')=='turn/start':payloads.append(req['params']['input'][0]['text'])
        elif req.get('method') is None:payloads.append(req['result']['contentItems'][0]['text'])
    assert len(payloads)==len(brain_records),(case,flags,len(payloads),len(brain_records))
    receiver=Receiver();issues=[];previous=0
    for raw,encoded in zip(brain_records,payloads):
        data=json.loads(encoded)
        assert data['toegestaan']
        errors=receiver.check(raw,data,previous)
        if errors:issues.append(dict(tick=raw['beurt'],issues=errors))
        previous=raw['beurt']
        if case=='compact' and previous==1:receiver.reset()
    if flags and flags[1]:assert not issues,(case,flags,issues)
    if not flags or not flags[0]:
        assert not any('LANGE VOORUIT-INSTRUCTIE' in req.get('vooruit_instructie','') for req in brain_records)
    if case=='two-app-scope':
        assert not any('LANGE VOORUIT-INSTRUCTIE' in req.get('vooruit_instructie','') for req in brain_records)
    if case in ('wrong-extra','window-change','marker-change','downgrade-uninvited') and flags and flags[0]:
        assert not events[3].get('local'),(case,flags,events[3])
    if case=='downgrade-uninvited' and flags and flags[0]:
        assert not events[4].get('local'),(case,flags,events[4])
    return dict(case=case,flags=list(flags),scripted_requests=len(payloads),
                text_bytes=sum(len(x.encode('utf-8')) for x in payloads),
                pre_task_methods=[x['method'] for x in preflight],
                exact_wire=len(payloads)-len(issues),wire_issues=issues,
                events=events,messages=records)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path);parser.add_argument('--stack',action='store_true')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    sys.path.insert(0,str(args.root.resolve()/'termux'))
    global live,link
    import live_brain as live
    import model_link as link
    if args.stack:
        from route_experiment import ExperimentOptions
        from dataclasses import FrozenInstanceError
        import live_verified as v
        offer=[dict(label=x,marker='Help') for x in PATH[1:6]]
        assert v.parse(offer)==() and len(v.parse(offer,allow_long=True))==5
        try:ExperimentOptions(long_forecast=1)
        except ValueError:pass
        else:raise AssertionError('nonboolean policy accepted')
        try:ExperimentOptions().long_forecast=True
        except FrozenInstanceError:pass
        else:raise AssertionError('mutable policy')
        combos=list(itertools.product((False,True),repeat=3))
    else:combos=[()]
    output=[]
    for flags in combos:
        for case in CASES:
            result=replay(args.root,flags,case)
            output.append(result)
        print(flags,'passed',len(CASES),flush=True)
    args.output.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
