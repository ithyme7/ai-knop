"""Read two synthetic sources, compare and prepare a draft in a third.
The test knows the expected answer but never gives it to the agent."""
from pathlib import Path
import random,time,secrets,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live
from live_progress import receipt
def run(seed):
    rng=random.Random(seed)
    apps=['Noord','Zuid','Notities']
    values=['Vandaag','Week','Maand'];rng.shuffle(values)
    prompt='Vergelijk de perioden van Noord en Zuid en schrijf de enige periode die ze allebei hebben in een nieuwe notitie in Notities. Gebruik alleen dat woord.'
    uid=secrets.token_hex(16);b=live.Brain();start=time.monotonic()
    pages=[0,0,0];seen=set();current=0;last=''
    try:
        for tick in range(1,14):
            name=apps[current]
            if current<2:
                if pages[current]:seen.add(name)
                labels=['Menu','Weergave'] if not pages[current] else [values[0],values[1+current]]
                items=[dict(type='nav',label=x) for x in labels]
            else:
                items=[dict(type='write',label='Leeg tekstveld')] if pages[current] else [dict(type='compose',label='Nieuwe notitie')]
            items+=[dict(type='app',label=a) for a in apps if a!=name]
            rng.shuffle(items)
            req=dict(tick=tick,run=uid,mode='assist',vision=False,apps=apps,current=current,
                     options=items,instant=True,ahead=True,goal=prompt,last=last,seen=[])
            step=b.step(req,[],lambda:False)
            assert step['action']=='choose',step['answer']
            option=items[step['index']-1];label=option['label'];kind=option['type']
            print(tick,name,label,step['value'],flush=True)
            last=receipt(kind,label,step['value'],name)
            if kind=='write':
                assert seen==set(apps[:2]) and step['value'].strip().casefold()==values[0].casefold(),values
                print('OK',tick,'decisions, draft correct, no real apps,',round(time.monotonic()-start,2),'s')
                return
            elif kind=='app':current=apps.index(label)
            elif kind=='compose':pages[2]=1
            elif label=='Weergave':pages[current]=1
            else:raise AssertionError(label)
        raise AssertionError('Too many steps')
    finally:b.close()
if __name__=='__main__' and '--real' in sys.argv:run(int(sys.argv[-1]))
