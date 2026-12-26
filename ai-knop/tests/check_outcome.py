"""A cross-app task with no specified route, changing content and a dead end.
Only synthetic labels reach the model. --real explicitly uses the Codex account."""
import sys,secrets,time,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live
from live_progress import receipt,NO_EFFECT
def run(seed,server):
    r=random.Random(seed)
    apps=['Noord','Zuid']
    choices=['Vandaag','Week','Maand'];r.shuffle(choices)
    shared=choices[0];other=choices[1:]
    goal='Welke tijdsweergave hebben de twee agenda-apps Noord en Zuid gemeen? Vergelijk de beschikbare perioden en laat me daarna weer in Noord. Geef de gedeelde periode als antwoord.'
    current=0;observed=set();pages=['main','main'];blocked=False;last=''
    b=live.Brain(server)
    uid=secrets.token_hex(16)
    begin=time.monotonic()
    try:
        for tick in range(1,14):
            here=apps[current]
            role=pages[current]
            buttons={'main':['Menu','Zoeken','Help'],'menu':['Weergave','Instellingen','Home'],
                     'settings':['Weergave','Info'],'calendar':[shared,other[current],'Home']}[role]
            if role=='calendar':observed.add(here)
            opts=[dict(type='nav',label=x) for x in buttons]+[dict(type='app',label=apps[1-current])]
            r.shuffle(opts)
            msg=dict(tick=tick,run=uid,mode='assist',vision=False,apps=apps,current=current,options=opts,instant=True,ahead=True,goal=goal,last=last,seen=[])
            a=b.step(msg,[],lambda:False)
            label=a['action'] if not a['index'] else opts[a['index']-1]['label']
            print(tick,here,role,label,'lokaal' if a['local'] else 'model',flush=True)
            if a['action']=='done':
                print('Reported',a['answer'],'expected',shared,'seen',sorted(observed))
                assert current==0 and set(apps)==observed and blocked
                assert shared.casefold() in a['answer'].casefold()
                print('OK',tick-1,'actions',round(time.monotonic()-begin,2),'seconds')
                return
            assert a['action']=='choose',a['answer']
            option=opts[a['index']-1]
            last=receipt(option['type'],label,'',here)
            if option['type']=='app':current=1-current
            elif role=='main' and label=='Menu':pages[current]='menu'
            elif role=='menu' and label in ('Weergave','Instellingen'):
                if current==1 and not blocked:
                    blocked=True;last=NO_EFFECT+' Kies een andere aanpak of vraag hulp.'
                else:pages[current]='calendar' if label=='Weergave' else 'settings'
            elif role=='settings' and label=='Weergave':pages[current]='calendar'
            elif label=='Home':pages[current]='main'
            else:raise AssertionError('The comparison does not call for changing a setting or choosing a period')
        raise AssertionError('No grounded result')
    finally:b.close()
if __name__=='__main__' and '--real' in sys.argv:
    run(int(sys.argv[-1]) if sys.argv[-1].isdigit() else 1,live.PhoneServer)

from live_progress import Progress,signature
request={'actief':'Notes','opties':[{'type':'nav','label':'Menu'},{'type':'named','label':'Noord'}],
         'doel':'Open Menu','modus':'Bedienen','gekozen_apps':['Notes'],'beeld':False}
cache=Progress(request)
first=cache.screen_signature(request)
assert first==signature(request) and cache.screen_signature(request) is first
request['opties'].reverse()
assert cache.screen_signature(request)==first
request['opties'][0]['label']='Zuid'
assert cache.screen_signature(request)==signature(request) and cache.screen_signature(request)!=first
request['actief']='Other'
assert cache.screen_signature(request)==signature(request)
print('OK | fresh labels and app are always compared before reusing a sorted signature')
