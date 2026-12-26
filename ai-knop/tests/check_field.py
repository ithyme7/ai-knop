"""Independent oracle for a comparison ending in a synthetic Android editor."""
import base64,contextlib,io,json,os,re,select,subprocess as sp,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as link,live_brain as live,live_trace as trace
from example_window import screen
APPS=['Materiaal','Testlab','Notities']
HEIGHT={'Lumen':151,'Parel':165,'Ceder':144,'Aster':148}
MEASURE={'Ceder':(900,10),'Aster':(1350,8),'Parel':(1710,9),'Lumen':(1540,8)}
def winner():
    match=[name for name in HEIGHT if HEIGHT[name]>=145 and MEASURE[name][0]<=1600]
    return min(match,key=lambda name:(-MEASURE[name][1],MEASURE[name][0]))
def note(name):
    weight,load=MEASURE[name]
    return (f'{name} heeft een hoogte van {HEIGHT[name]} cm, een gewicht van {weight} gram '
            f'en een draagvermogen van {load} kg.')
def verify(text):
    name=winner()
    assert name in text and not any(other in text for other in HEIGHT if name!=other),('wrong name',text)
    weight,load=MEASURE[name]
    flat=re.sub(r'(?<=\d)[ .](?=\d{3}\b)','',text.casefold())
    for name,value,unit in [('height',HEIGHT[name],'cm'),('weight',weight,'gram|g'),('capacity',load,'kg')]:
        assert re.search(r'(?<![\d.,])'+str(value)+r'(?:[.,]0)?\s*(?:'+unit+r')\b',flat),(name,text)
    assert len(flat)<=250
def picture(app,state):
    if app==0:
        if state=='home':return screen('Statieven',[('Menu','Catalogus'),('Overzicht','Alle modellen')],APPS[app])
        return screen('Hoogte per statief',[(name,str(cm)+' cm') for name,cm in HEIGHT.items()],APPS[app])
    if app==1:
        if state=='home':return screen('Metingen',[('Bibliotheek','Specificaties')],APPS[app])
        return screen('Gewicht en draagvermogen',[(name,f'{g} gram   -   draagt {kg} kg') for name,(g,kg) in MEASURE.items()],APPS[app])
    if state=='home':return screen('Notities',[('Nieuwe notitie','Tekst')],APPS[app])
    return screen('Bewerken',[('Titel','Leeg'),('Notitie','Leeg'),('Verzenden','')],APPS[app])
class Script:
    """An optimistic controller. It only operates on synthetic option lists."""
    def __init__(self,mode):
        self.mode=mode;self.early=False;self.wrong=False;self.measured=False
    def close(self):pass
    def ask(self,r,images,cancel):
        items={o['label']:o['index'] for o in r['opties'] if o['type']!='zonder_effect'}
        app=r['actief'];value=''
        if app==APPS[0]:
            if 'Menu' in items:target='Menu'
            elif 'Overzicht' in items:target='Overzicht'
            else:target=APPS[2] if self.mode=='early' else APPS[1]
        elif app==APPS[1]:
            if 'Bibliotheek' in items:target='Bibliotheek'
            else:self.measured=True;target=APPS[2]
        elif not self.measured and self.early:target=APPS[1]
        elif 'Nieuwe notitie' in items:
            target='Nieuwe notitie'
            if not self.measured:self.early=True
        else:
            target='Leeg tekstveld'
            if not self.measured:self.early=True
            if self.mode=='wrong' and not self.wrong:
                self.wrong=True;value='Parel is 165 cm hoog, weegt 1710 gram en heeft een draagvermogen van 9 kg.'
            elif self.mode=='list':
                assert any(o.get('meerdere_regels') for o in r['opties'] if o['type']=='write')
                value='Aster\nHoogte 148 cm\nGewicht 1350 gram\nDraagvermogen 8 kg'
            else:value=note(winner())
        return dict(action='choose',index=items[target],x=0,y=0,value=value,answer='Verder')
def run(args,real):
    if not real:
        manual=trial(args+['manual'],'normal')
        trial(args+['short'],'normal')
        trial(args+['scoped'],'normal')
    for mode in (['model'] if real else ['normal','wrong','early','list']):
        d=trial(args,mode)
        if not real and mode=='normal':
            assert d['steps']==manual['steps'] and d['tick']==manual['tick']
            assert d['phases'][5]==d['phases'][6]==0
            assert d['ms']<manual['ms'] and d['perf'][2]<=manual['perf'][2]
            print('Same task, virtual Android time saved',manual['ms']-d['ms'],'ms excluding human reaction time')
def trial(args,mode):
    real=mode=='model';frames={};total=0
    with tempfile.TemporaryFile() as temp,tempfile.TemporaryDirectory() as h:
        start=time.monotonic()
        client=link.Session(temp.fileno(),'c'*32)
        client.trace=trace.Trace(h)
        if not real:client.brain=live.Brain(lambda:Script(mode))
        def send(kind,**extra):
            data=dict(kind=kind,seq=client.last+1,key=client.key,v=1,**extra)
            link.write_frame(client.fd,0,data)
            with contextlib.redirect_stdout(io.StringIO()):client.process(client.incoming())
            result=link.read_frame(client.fd,link.REPLY,True)
            assert result.get('kind') not in ('error','busy',None),result.get('answer')
            return result
        process=sp.Popen(args,stdin=sp.PIPE,stdout=sp.PIPE,text=True,bufsize=1)
        corrective=0
        try:
            assert send('link',client=33,controls=True,capture=True)['kind']=='ready'
            for step in range(1,27):
                assert select.select([process.stdout],[],[],8)[0]
                line=process.stdout.readline().rstrip('\n')
                if line.startswith('END\t'):
                    packet=json.loads(line.split('\t',1)[1])
                    assert packet.pop('kind')=='stop'
                    assert packet['report']=='klaar',packet
                    assert send('stop',**packet)['kind']=='ready'
                    break
                assert line,(step,process.poll())
                run_id,tick,goal,last,current,*options,extra,state=line.split('\t')
                batch=json.loads(extra)
                assert batch.pop('kind')=='step'
                assert int(tick)==step and len(goal)<=1200
                app=int(current)
                rows=[dict(type=t.split(':',1)[0],label=t.split(':',1)[1]) for t in options]
                for option in rows:
                    if option['type']=='write-lines':option.update(type='write',multiline=True)
                    elif option['type']=='write':raise AssertionError('missing multiline capability')
                assert not any('Verzenden' in o['label'] for o in rows)
                if (app,state) not in frames:
                    frames[app,state]=picture(app,state) if real else b'\xff\xd8'+bytes([app,step])+b'\xff\xd9'
                image=frames[app,state]
                os.pwrite(client.fd,image,link.MEDIA)
                before=time.monotonic()
                r=send('step',run=run_id,tick=step,task=True,goal=goal,last=last,current=app,apps=APPS,
                    mode='assist',vision=True,options=rows,images=[len(image)],fastView=True,instant=False,**batch)
                total+=time.monotonic()-before
                assert r['kind']=='decision'
                opt=rows[r['index']-1] if r['index'] else {}
                if real:print('step',step,APPS[app],state,'local' if r.get('local') else 'model',round(1000*(time.monotonic()-before)),'ms',r['action'],opt.get('label',''),r.get('reason',''),r.get('reached'),r.get('total'),flush=True)
                if r['action']=='wait' and r.get('reason') in ('controle','herstel'):corrective+=1
                assert r['action'] in ('choose','wait'),r.get('answer')
                if opt.get('type') in ('write','compose'):
                    assert (0,'data') in frames and (1,'data') in frames,('unread source',mode)
                    if opt['type']=='write':verify(r['value'])
                value=base64.b64encode(r['value'].encode()).decode()
                process.stdin.write('\t'.join((r['action'],str(r['index']),value,str(r['local']),r.get('reason','')))+'\n')
                process.stdin.flush()
            assert process.wait(timeout=6)==0
            ok,raw=process.stdout.readline().strip().split('\t')
            body=base64.b64decode(raw).decode()
            assert ok=='OK';verify(body)
            if mode=='list':assert body=='Aster\nHoogte 148 cm\nGewicht 1350 gram\nDraagvermogen 8 kg'
            d=client.trace.store.recent()[1][0]
            assert d['steps']==packet['count'] and d['tick']==step-1 and d['source']==3 and not d['gaps']
            ids=[event[2] for event in d['rows']]
            assert 33 in ids and ids.count(12)==1 and 39 in ids
            if args[-1]=='manual':assert ids.count(25)==ids.count(26)==2
            else:assert ids.count(26)==1 and 25 not in ids and 27 not in ids and ids.index(26)<ids.index(12)
            if mode in ('wrong','early'):assert corrective>=1
            if not real:assert 13 in ids
            assert not any(s in str(d) for s in (*APPS,*HEIGHT,'Tekstveld'))
            print('PASS',mode,args[-1] if args[-1] in ('manual','short','scoped') else 'panel','•',ids.count(25),'step prompts,',d['steps'],'actions,',d['tick'],'frames,',d['model'],'model decisions,',d['local'],'local;',
                  '%.2fs decisions, %.2fs total; body read back, title untouched, no send'%(total,time.monotonic()-start),flush=True)
            print('Fixture clock',d['ms'],'ms; preview',d['phases'][9],'ms; scans',d['perf'][2],'; review',d['phases'][5],'ms',flush=True)
            return d
            if real:print('Verified synthetic body:',body)
        finally:
            client.brain.close()
            if process.poll() is None:process.terminate();process.wait(timeout=4)
            process.stdin.close();process.stdout.close()
