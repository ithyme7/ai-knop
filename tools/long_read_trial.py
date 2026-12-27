"""Resume a generated long list on the original phone model pipeline.

The prefix is scripted to make both versions see the same inputs. From
the final page onward all decisions are real Codex calls with --model.
The oracle requires both the answer and access to each original page,
either retained on reconnection or reached again. No device input.
"""
import argparse
import json
import random
import time
import uuid
from detour_trial import Prefix
from rejoin_trial import example,grade
from route_trial import render,live,progress


def make_pages(seed,size):
    goal,original,names,expected=example(seed)
    rng=random.Random(seed+1)
    middle=rng.randrange(3,size-3)
    anchors=[0,middle,size-1]
    subject=original[0][0].split(' - ')[0]
    unit=original[0][1][0][1].split(' ')
    pages=[]
    for p in range(size):
        title=subject+' - '+str(p+1)+' van '+str(size)
        if p in anchors:
            pairs=original[anchors.index(p)][1]
        else:
            pairs=[('Route '+str(100+3*p+k),unit[0]+' '+str(rng.randrange(11,99))+' '+unit[-1])
                    for k in range(3)]
        rows=[[56,114,890,164,1,title]]
        for k,(name,text) in enumerate(pairs):
            y=(231+176*k)*1000//960
            rows.extend([[69,y,780,y+41,0,name],[69,y+64,900,y+104,0,text]])
        pages.append((title,pairs,rows))
    return goal,pages,names,expected,anchors


def trial(seed,size=11,replay=False):
    goal,pages,names,expected,anchors=make_pages(seed,size)
    rng=random.Random(seed+2)
    frames=[render(title,pairs,rng.randrange(4)) if not replay else b'fixture'+bytes([i])
            for i,(title,pairs,_) in enumerate(pages)]
    brain=live.Brain(lambda:Prefix(list(range(size))))
    brain.wide_answers=True
    meta=dict(goal=goal,run=uuid.uuid4().hex,mode='assist',apps=['Gids'],
              current=0,task=True,vision=True,fastView=True,ahead=True)
    pos=0
    last=answer=''
    restart=None
    path=[]
    available=set()
    try:
        for tick in range(1,3*size+1):
            if tick==size:
                if pos!=size-1:raise AssertionError('Failed scripted prefix')
                brain.factory=live.PhoneServer
                brain.reconnect()
                restart=time.monotonic()
            options=[]
            if pos<size-1:options.append(dict(type='scroll',label='Omlaag'))
            if pos:options.append(dict(type='scroll',label='Omhoog'))
            rng.shuffle(options)
            packet=dict(meta,last=last,tick=tick,options=options,
                        regions=[1]*len(options),readout=pages[pos][2])
            if replay and restart is not None:
                # A fixture should also account for the last page
                # consuming its own slot before the model is invoked.
                tracker=brain.server.observed
                tracker.observe(live.observation(packet,[frames[pos]]))
                kept=sorted(tracker.excerpts)
                return dict(anchors=[a+1 for a in anchors],retained=kept,
                            enough=all(i+1 in kept for i in anchors))
            prior=time.monotonic()
            reply=brain.step(packet,[frames[pos]],lambda:False)
            action=reply['action']
            label=options[reply['index']-1]['label'] if action=='choose' else ''
            if restart is not None:
                if tick==size:
                    kept=sorted(brain.server.observed.excerpts)
                    for i in kept:
                        if tuple(tuple(r) for r in pages[i-1][2])==brain.server.observed.excerpts[i]:
                            available.add(i-1)
                available.add(pos)
                path.append([pos,action,label,round(1000*(time.monotonic()-prior)),reply.get('local',False)])
            if action=='choose':
                pos+=1 if label=='Omlaag' else -1
                last=progress.receipt('scroll',label,'','Gids')
            elif action=='wait':
                last='Wacht op de app'
            else:
                answer=reply.get('answer','')
                break
    finally:
        brain.close()
    if not path or restart is None:raise AssertionError('No recovery decision')
    # Reuse the strict three-source answer checker. The source mapping is
    # derived from observations, never a proof index supplied by the model.
    seen=sorted(anchors.index(p) for p in available if p in anchors)
    oracle=[(k,'visited') for k in seen]+[(0,path[-1][1])]
    ok=seen==[0,1,2] and grade(oracle,names,answer,expected)
    return dict(seed=seed,channel='scripted prefix, simulated pages, real Codex recovery',
                prefix=size-1,goal=goal,answer=answer,expected=expected,
                verified=ok,retained=kept,anchors=[i+1 for i in anchors],path=path,
                model_rounds=sum(not p[4] for p in path),
                actions=sum(p[1]=='choose' for p in path),
                elapsed_ms=round(1000*(time.monotonic()-restart)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--model',action='store_true')
    mode.add_argument('--replay-only',action='store_true')
    p.add_argument('--seed',type=int)
    p.add_argument('--pages',type=int,default=11,choices=range(10,25))
    a=p.parse_args()
    seed=a.seed if a.seed is not None else random.SystemRandom().getrandbits(32)
    result=trial(seed,a.pages,a.replay_only)
    print(json.dumps(result,ensure_ascii=False))
    raise SystemExit(0 if result.get('verified',True) else 1)
