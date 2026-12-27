"""Let Codex control an entire fictional, scrollable catalogue.

No scripted moves. The model may explore cards and tabs, choose one scroll,
request a reading group or change its mind. Keep an independent account of
which JPEGs were actually submitted to the model. Android movement receipts
are simulated. No live device input or real app content.
"""
import argparse
import json
import random
import time
import uuid
from card_trial import Catalog
from long_read_trial import make_pages
from rejoin_trial import grade
from route_trial import live


class Delivery:
    def __init__(self):
        self.sent=[]
        self.sources={}

    def server(self):
        ledger=self

        class Measured(live.PhoneServer):
            def structured(self,request,images,cancel,schema,effort='low'):
                orders=request.get('schermdelen',{}).get('volgorde',[request['beurt']])
                if len(images)!=len(orders):raise AssertionError('unmatched image group')
                entries=[]
                for tick,frame in zip(orders,images):
                    expected,view=ledger.sources[tick]
                    if expected!=frame:raise AssertionError('wrong page in group')
                    entries.append(view)
                start=time.monotonic()
                result=super().structured(request,images,cancel,schema,effort)
                ledger.sent.append(dict(views=entries,ms=round(1000*(time.monotonic()-start))))
                return result
        return Measured()


def trial(seed,size=11,groups=True,native=False):
    catalog=Catalog(seed)
    goal,pages,names,expected,anchors=make_pages(seed,size)
    # A reading task with no prescribed navigation. Use a single shared
    # surface. The actual model chooses whether to request grouping at all.
    goal=goal.partition('. Geef')[0]+'. Geef de namen en hun waarden in deze volgorde.'
    catalog.pages=pages
    notes=[p[2] for p in pages]
    meta=dict(goal=goal,run=uuid.uuid4().hex,mode='assist',apps=['Gids'],
              current=0,task=True,vision=True,fastView=True,ahead=True)
    delivered=Delivery()
    if native:
        from trial_transport import InstalledSession
        from readout_trial import installed
        version=installed()[0]
        if version<83:raise RuntimeError('AI-knop 12.3 or later required')
        brain=InstalledSession(version)
        brain.session.brain.factory=delivered.server
    else:
        brain=live.Brain(delivered.server)
        brain.wide_answers=True
    last=answer=''
    path=[]
    started=time.monotonic()
    try:
        for tick in range(1,3*size+1):
            choices,image,rows=catalog.scene(notes)
            mode=catalog.mode
            view=catalog.pos if mode=='list' else mode
            delivered.sources[tick]=(image,view)
            packet=dict(meta,last=last,tick=tick,options=[x[0] for x in choices],
                        regions=[x[1] for x in choices])
            if rows:packet['readout']=rows
            if groups and mode=='list':
                packet['pageLane']=2 if last=='Scroll omlaag' else 1
            reply=brain.step(packet,[image],lambda:False)
            action=reply['action']
            choice=choices[reply['index']-1] if action=='choose' else None
            path.append([view,action,choice and choice[2],reply.get('local',False)])
            if choice:
                last=catalog.execute(choice)
            elif action=='wait':
                last='Wacht op de app'
            else:
                answer=reply.get('answer','')
                break
    finally:
        brain.close()
    visible=set(v for call in delivered.sent for v in call['views'] if type(v) is int)
    present=[i for i in anchors if i in visible]
    oracle=[(anchors.index(i),'visited') for i in present]+[(0,path[-1][1])]
    ok=len(present)==3 and grade(oracle,names,answer,expected)
    return dict(seed=seed,channel='generated catalogue with Codex, simulated UI',
                loopback=native,grouping_offered=groups,goal=goal,expected=expected,answer=answer,
                verified=ok,anchors=anchors,delivered=sorted(visible),pages=size,
                model_rounds=len(delivered.sent),model_ms=sum(s['ms'] for s in delivered.sent),
                batches=[s['views'] for s in delivered.sent],path=path,
                local=sum(bool(s[3]) for s in path),actions=sum(s[1]=='choose' for s in path),
                tab_actions=sum(s[2] in ('tabs','swap','catalog','news') for s in path),
                elapsed_ms=round(1000*(time.monotonic()-started)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',action='store_true',required=True)
    p.add_argument('--seed',type=int)
    p.add_argument('--pages',type=int,default=11,choices=range(10,25))
    p.add_argument('--single',action='store_true')
    p.add_argument('--native',action='store_true',help='Use installed model link in loopback')
    a=p.parse_args()
    seed=a.seed if a.seed is not None else random.SystemRandom().getrandbits(32)
    result=trial(seed,a.pages,not a.single,a.native)
    print(json.dumps(result,ensure_ascii=False))
    raise SystemExit(0 if result['verified'] else 1)
