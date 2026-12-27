"""Measure whether a resumed agent can tell which entrances it tried.

No device touches. The generated index changes order on return. Destinations
share the same title, as happens with generic lists and detail pages. The
prefix visits all but one in random order, then interrupts the model. The
oracle requires the requested destination and the exact generated value.
"""
import argparse
import json
import random
import re
import time
import uuid

from route_trial import render,live,progress


class Prefix(live.PhoneServer):
    def __init__(self,moves):
        super().__init__()
        self.moves=moves

    def structured(self,r,images,cancel,schema,effort='low'):
        label=self.moves[r['beurt']-1]
        k=next(o['index'] for o in r['opties'] if o['label']==label)
        result=dict(action='choose',index=k,bewijs=[0],x=0,y=0,value='',na_openen='',
                    answer='Ik controleer een onderdeel.',eindplek='',
                    doelen=[dict(resultaat='De gevraagde tijdsduur',app='Gids',soort='lezen')])
        return json.dumps({k:result[k] for k in schema['required']})


def trial(seed,mode='model',seen=False):
    rng=random.Random(seed)
    labels=rng.sample(['Noord','West','Oost','Zuid','Centrum','Markt','Station','Haven'],4)
    titles=rng.sample(['Berk','Iris','Zeven','Lucht','Zilver','Koper','Paarse hei','Wilg'],4)
    values=rng.sample(range(21,190),4)
    correct=random.Random(seed+1).randrange(3) if seen else 3
    target=labels[correct]
    back='Eén scherm terug'
    moves=[v for label in labels[:-1] for v in (label,back)]
    goal=('Vind in Gids de duur van de activiteit '+titles[correct]+'. '
          'Geef het aantal minuten en laat de activiteit in beeld.')
    brain=live.Brain(lambda:Prefix(moves))
    brain.wide_answers=True
    meta=dict(goal=goal,run=uuid.uuid4().hex,mode='assist',apps=['Gids'],
              current=0,task=True,vision=True,fastView=True,ahead=True)
    view=None
    last=answer=''
    path=[]
    frames={}
    start=None
    try:
        for tick in range(1,len(moves)+15):
            scripted=tick<=len(moves)
            if not scripted and start is None:
                if view is not None:raise AssertionError('Did not return')
                brain.factory=live.PhoneServer
                brain.reconnect()
                start=time.monotonic()
            options=[]
            if view is None:
                title='Kies een locatie'
                menu=rng.sample(labels,len(labels))
                pairs=[(name,'Bekijk programma') for name in menu]
                for i,label in enumerate(menu):
                    top=(231+176*i)*1000//960
                    options.append(dict(type='review',label=label,content=True,
                                         rect=[69,top,780,top+41],role=4))
                # Accessibility traversal order need not match screen order.
                rng.shuffle(options)
                zones=[1]*len(options)
            else:
                i=labels.index(view)
                title='Programma'
                pairs=[(titles[i],str(values[i])+' minuten')]
                options=[dict(type='back',label=back)]
                zones=[0]
            key=title,tuple(pairs)
            if key not in frames:
                frames[key]=render(title,pairs,rng.randrange(4)) if mode=='model' else str(key).encode()
            rows=[[56,114,890,164,1,title]]
            for j,(label,sub) in enumerate(pairs):
                top=(231+176*j)*1000//960
                rows.extend([[69,top,780,top+41,0,label],[69,top+64,900,top+104,0,sub]])
            packet=dict(meta,last=last,tick=tick,options=options,regions=zones,readout=rows)
            if mode=='replay' and not scripted:
                data=live.observation(packet,[frames[key]])
                brain.progress.observe(data,[frames[key]])
                return dict(labels=labels,options=[o['label'] for o in options],
                            delta=brain.progress.delta,trail=brain.progress.trail)
            reply=brain.step(packet,[frames[key]],lambda:False)
            action=reply['action']
            choice=options[reply['index']-1] if action=='choose' else None
            if not scripted:
                path.append([view,action,choice and choice['label'],reply.get('local',False)])
            if choice:
                last=progress.receipt(choice['type'],choice['label'],'','Gids')
                view=None if view else choice['label']
            elif action=='wait':
                last='Wacht op de app'
            else:
                answer=reply.get('answer','')
                break
    finally:
        brain.close()
    if not path or start is None:raise AssertionError('Interrupted scripted prefix')
    return dict(seed=seed,goal=goal,channel='scripted prefix, simulated menu, real Codex recovery',
                prefix=moves,expected=values[correct],correct_route=target,seen=seen,answer=answer,path=path,
                verified=(path[-1][1]=='done' and path[-1][0]==target and
                          re.findall(r'[0-9]+',answer)==[str(values[correct])]),
                repeated=sum(p[2] in labels[:-1] for p in path),
                actions=sum(p[1]=='choose' for p in path),model_rounds=sum(not p[3] for p in path),
                elapsed_ms=round(1000*(time.monotonic()-start)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--model',action='store_true')
    mode.add_argument('--replay-only',action='store_true')
    p.add_argument('--seed',type=int)
    p.add_argument('--seen',action='store_true',help='Correct route must be visited again')
    a=p.parse_args()
    seed=a.seed if a.seed is not None else random.SystemRandom().getrandbits(32)
    result=trial(seed,'replay' if a.replay_only else 'model',a.seen)
    print(json.dumps(result,ensure_ascii=False))
    raise SystemExit(0 if result.get('verified',True) else 1)
