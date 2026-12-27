"""Verify the mobile planner's reading memory across a long task in Termux.

Use short unpaced runs by default. --seconds 28800 spaces out the SAME
iterations over 8 hours on the foreground process clock. No wake lock,
network, Android UI, account, model quota, app data or permanent state.
The replay supplies deterministic actions and synthetic byte markers for
frames. It can only answer using the observations it is shown after restart.
"""
import argparse
import json
import os
from pathlib import Path
import random
import resource
import sys
import time
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'termux'))
import live_brain as live
import live_scan as scan

def require(value):
    if not value:
        raise AssertionError('Continuity invariant failed')

def age():
    if hasattr(time,'CLOCK_BOOTTIME'):
        return time.clock_gettime(time.CLOCK_BOOTTIME)
    return time.monotonic()

def table(seed):
    rng=random.Random(seed)
    catalogue=rng.sample(range(1,9999),9)
    def rows(tick,end):
        idx=(tick-1 if tick<=2 else 8 if tick==end else 2+tick%5)
        offset=tick%7
        return [[30,70+offset,640,125+offset,1,'Techniek'],
                [55,200,633,241,0,'Locatie '+str(idx)],
                [50,260,824,302,0,'Aantal %04d'%catalogue[idx]]]
    return rows

def frame(i):
    # Arbitrary markers in place of real JPEG bytes, for the loop only.
    return b'\xff\xd8'+i.to_bytes(4,'big')+b'\xff\xd9'

def run(count,seconds=0,seed=603):
    read=table(seed)
    turns=0
    shown=0
    scratch=[]
    class Replay(live.PhoneServer):
        def structured(self,data,imgs,cancel,form,effort='low'):
            nonlocal turns,shown
            turns+=1
            tick=data['beurt']
            order=list(range(tick-len(imgs)+1,tick+1))
            require(imgs==[frame(i) for i in order])
            sections=data.get('schermdelen',{})
            if len(imgs)>1:
                require(sections.get('volgorde')==order)
                scratch.extend(imgs[:-1])
            received={p['beurt']:p['regels'] for p in sections.get('leesregels',())}
            received[tick]=data['leesregels']
            require(set(received)==set(order))
            for n in order:
                require([list(row) for row in received[n]]==read(n,count))
            shown+=len(order)
            final=tick==count
            if final:
                prior={p['beurt']:p['regels'] for p in data.get('eerdere_leesregels',())}
                require(2 in prior and data['resultaatcontrole']['waarnemingen']['2'].get('alleen_leesregels'))
                answer=' '.join(row[-1].split()[-1] for row in (prior[2][2],received[tick][2]))
            result=dict(action='done' if final else 'choose',index=0 if final else scan.down(data),
                        x=0,y=0,value='',answer=answer if final else 'Volgende deel',
                        bewijs=[2,tick] if final else [0,0],na_openen='' if final else 'lees:4')
            if tick==1:
                result.update(doelen=[dict(soort='lezen',app='Gids',resultaat=key)
                                     for key in ('Locatie 1','Locatie 8')],eindplek='')
            return json.dumps({k:result[k] for k in form['required']})

    common=dict(goal='Wat zijn de aantallen bij locatie 1 en locatie 8 in Gids? Geef ze in volgorde.',
                run=uuid.uuid4().hex,apps=['Gids'],current=0,task=True,mode='assist',
                vision=True,fastView=True,ahead=True)
    b=live.Brain(Replay)
    start,boot,cpu=time.monotonic(),age(),time.process_time()
    interval=seconds/(count-1)
    pause_max=0
    def report(i,done=False):
        try:rss=int(Path('/proc/self/statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE')//1024
        except (ValueError,OSError,IndexError):rss=-1
        print(json.dumps(dict(observed=i,delivered=shown,model_simulated=turns,elapsed=round(age()-boot,2),
            active=round(time.monotonic()-start,2),cpu_seconds=round(time.process_time()-cpu,3),
            rss_kib=rss,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            max_late_s=round(pause_max,2),complete=done)),flush=True)
    try:
        for tick in range(1,count+1):
            target=boot+interval*(tick-1)
            wait=target-age()
            if wait>0:time.sleep(wait)
            pause_max=max(pause_max,age()-target)
            if tick==count:
                require(not b.server.group.captures)
                b.reconnect()
            choices=[dict(type='scroll',label='Omlaag')] if tick<count else []
            if tick>1:choices.append(dict(type='scroll',label='Omhoog'))
            op=dict(common,tick=tick,options=choices,readout=read(tick,count),
                    pageLane=1 if tick==1 else 2,last='Scroll omlaag' if tick>1 else '')
            r=b.step(op,[frame(tick)],lambda:False)
            require(not any(any(p) for p in scratch))
            scratch.clear()
            plan=b.server.observed
            require(len(plan.facts)<=32 and len(plan.excerpts)<=8 and len(b.progress.readout_visits)<=24)
            if tick>=5:
                require(2 in plan.excerpts and not plan.supports(dict(app='Gids',soort='openen'),2))
            if tick<count:
                require(r['action']=='choose' and r['index']==1)
                if tick==5 or seconds and tick%max(1,count//96)==0:report(tick)
            else:
                expected=' '.join(read(n,count)[2][-1].split()[-1] for n in (2,tick))
                require(r['action']=='done' and r.get('answer')==expected and plan.proofs==[2,tick])
                require(shown==count)
    finally:b.close()
    require(not b.active and not b.server)
    report(count,True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--visits',type=int,default=2002)
    parser.add_argument('--seconds',type=int,default=0)
    parser.add_argument('--seed',type=int,default=603)
    args=parser.parse_args()
    if not (10<=args.visits<=100002 and args.visits%4==2 and 0<=args.seconds<=28800
            and args.seconds<=60*(args.visits-1)):
        parser.error('Use 4n+2 visits and intervals of at most 60 seconds')
    run(args.visits,args.seconds,args.seed)
