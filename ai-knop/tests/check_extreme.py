"""Synthetic phone only. --model uses the installed ephemeral Codex runtime.
The test moves between independent apps, feeds their actual page pixels and
validates the final screen, source observations and computed answer itself."""
from pathlib import Path
import sys,time,re,tempfile,os
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from example_window import screen
import live_brain as live,model_link as link,live_trace as trace
from live_progress import receipt,REJECTED
real='--model' in sys.argv
recovery='--recovery' in sys.argv
choice=recovery or '--choice' in sys.argv
changed=recovery or '--changed' in sys.argv
wrong='--wrong' in sys.argv
ordinal='--ordinal' in sys.argv
assert not ordinal or (choice and not real)
preference='14 minuten graag' if recovery else 'Doe maar de tweede' if ordinal else 'Veertien minuten'
assert not wrong or (choice and not real)
assert not (choice and changed) or (recovery and not wrong and not ordinal)
apps=['Podiumgids','Vervoer','Wandelkaart']
goal=('Vergelijk Podiumgids, Vervoer en Wandelkaart. Vertrek na 18.30, neem de rit die het vroegst aankomt. '
      'Welke voorstelling kan ik het eerst halen met de looptijd per zaal en minstens 5 minuten speling? '
      'Geef titel, vertrek, aankomst, looptijd, aanvang en speling. Open de detailpagina van de winnaar en eindig in Podiumgids.')
assert len(goal)<=350
# 18:44 -> 18:55. A: 19:09 too late, B: 19:12 fits, C: 19:01 fits
# and starts earlier. D: 19:04 too late. One trip leaves too early.
shows=[('De laatste brug','19.12 uur  -  Zaal A'),('Blauwe lucht','19.24 uur  -  Zaal B'),
       ('Zeewind','19.13 uur  -  Zaal C'),('Orion','19.08 uur  -  Zaal D')]
rides=[('Lijn Noord','18.31 naar 18.58'),('Sneldienst','18.28 naar 18.46'),('Lijn West','18.44 naar 18.55')]
walks=[('Zaal C','6 minuten'),('Zaal A','14 minuten'),('Zaal D','9 minuten'),('Zaal B','17 minuten')]
if choice:
    # The answer changes which show wins. Do not feed the answer until a
    # genuine, scoped question has been received through the normal channel.
    goal=('Vraag me eerst of ik vijf of veertien minuten speling wil. Gebruik mijn keuze bij het vergelijken. '
        +goal.replace('minstens 5 minuten speling','minstens de door mij gekozen speling'))
    assert 350<len(goal)<=1200
    shows[1]=('Blauwe lucht','19.28 uur  -  Zaal B')
    walks[3]=('Zaal B','16 minuten')
if changed:
    goal+=(' Controleer de begintijd van de eerste winnaar nogmaals op de detailpagina. '
           'De detailpagina is leidend. Reken bij een afwijking opnieuw, vermeld ook de gewijzigde titel '
           'en het nieuwe tijdstip en open de detailpagina van de uiteindelijke winnaar.')
if recovery:
    # A and D fit with five minutes. With fourteen, C wins initially but
    # becomes ineligible on inspection. B is then the only valid choice.
    shows[0]=('De laatste brug','19.20 uur  -  Zaal A')
    shows[2]=('Zeewind','19.16 uur  -  Zaal C')
    shows[3]=('Orion','19.10 uur  -  Zaal D')
    goal=goal.replace('Gebruik mijn keuze bij het vergelijken.',
        'Gebruik mijn keuze bij het vergelijken. Lees eerst het programma, dan de ritten en tot slot de looproutes.')
def nav(label):return dict(type='nav',label=label)
def row(i,label):
    return dict(type='review',label=label,rect=[40,(200+i*150)*1000//850,960,(323+i*150)*1000//850],content=True)
class Phone:
    def __init__(self):
        self.active=0;self.pages=['home']*3;self.fail=True;self.seen=set()
        self.last='';self.actions=0;self.images={};self.first=''
        self.revised=False;self.events=[[0,0,1]];self.since=time.monotonic()
    def mark(self,code):
        self.events.append([int((time.monotonic()-self.since)*1000),self.active,code])
    def batch(self,*codes):
        for code in codes:self.mark(code)
        current,self.events=self.events,[]
        return current
    def view(self):
        i=self.active;p=self.pages[i]
        if changed and i==0 and p=='2':self.revised=True
        key=(i,p,self.fail,self.revised)
        current=list(shows)
        if self.revised:current[2]=('Zeewind','19.03 uur  -  Zaal C')
        self.seen.add((i,p));o=[]
        if p=='home':
            if i==0:
                title='Voorstellingen van vanavond'
                data=[('Menu','Programma en zalen'),('Meer opties','Ander overzicht van programma')]
                o=[nav('Menu'),nav('Meer opties')]
            elif i==1:
                title='Rit naar het theater'
                data=[('Overzicht','Vertrek en aankomst')];o=[nav('Overzicht')]
            else:
                title='Looproutes vanaf de halte'
                data=[('Kaart','Looptijden naar zalen')];o=[nav('Kaart')]
        elif p=='list':
            title=['Programma','Vertrek en aankomst','Vanaf de aankomsthalte'][i]
            data=[current,rides,walks][i]
            if i==0:
                if self.revised:data=[data[k] for k in (3,0,2,1)]
                o=[row(j,name) for j,(name,_) in enumerate(data)]
        else:
            title,when=current[int(p)]
            data=[('Aanvang en locatie',when),('Informatie','Theater aan de rivier')]
            if self.revised and p=='2':data[1]=('Gewijzigd','Eerder dan de oude lijst')
        if p!='home':o.append(dict(type='back',label='Eén scherm terug'))
        o.extend(dict(type='app',label=a) for a in apps if a!=apps[i])
        if key not in self.images:self.images[key]=screen(title,data,apps[i].upper()) if real else repr(key).encode()
        return o,self.images[key]
    def move(self,a,options):
        k=a['action']
        if k=='wait':self.last='Wacht op de app';return
        assert k=='choose',a
        item=options[a['index']-1];label=item['label'];kind=item['type'];i=self.active
        self.last=receipt(kind,label,a['value'],apps[i])
        if kind=='app':self.active=apps.index(label)
        elif kind=='back':self.pages[i]='home' if self.pages[i]=='list' else 'list'
        elif kind=='nav':
            if self.fail and i==0:
                self.mark(13);self.fail=False;self.last=REJECTED+' Kies een andere ingang.';self.first=label;return
            assert not (i==0 and label==self.first),'replayed failed navigation'
            self.pages[i]='list'
        elif kind=='review':self.pages[i]=str([n for n,_ in shows].index(label))
        else:raise AssertionError(kind)
        self.mark({'app':5,'back':11}.get(kind,9))
        self.actions+=1
    def verify(self,a):
        assert self.active==0 and self.pages[0]==('1' if choice or changed else '2') and not self.fail,(self.active,self.pages)
        assert all((i,'list') in self.seen for i in range(3)),self.seen
        text=a['answer'].casefold()
        values=('blauwe lucht',r'19[.:h ]28',r'\b(16|zestien)\b',r'\b(17|zeventien)\b') if choice else (
                'zeewind',r'19[.:h ]13',r'\b(6|zes)\b',r'\b(12|twaalf)\b')
        if changed:
            assert self.revised and (0,'2') in self.seen
            values=('zeewind',r'19[.:h ]0?3\b',*values) if recovery else (
                'zeewind',r'19[.:h ]0?3\b','blauwe lucht',r'19[.:h ]24',r'\b(17|zeventien)\b',r'\b(12|twaalf)\b')
        for token in (r'18[.:h ]44',r'18[.:h ]55',*values):
            assert re.search(token,text),(token,text)
        if 'total' in a:assert a['reached']==a['total'] and a['total']>0
class ModelFixture:
    def close(self):pass
    def ask(self,r,images,cancel):
        wanted=['Menu','Meer opties','Vervoer','Overzicht','Wandelkaart','Kaart','Podiumgids','Zeewind']
        t=r['beurt']
        if choice:
            if t==1:return dict(action='ask',reason='keuze',index=0,x=0,y=0,value='',
                answer='Wil je vijf of veertien minuten speling?' if ordinal or recovery else 'Hoeveel minuten speling wil je?')
            assert r['antwoord_op_vraag']['antwoord']==preference
            if not wrong and not recovery:wanted[-1]='Blauwe lucht'
            t-=1
            if recovery and t>5:t-=1
            if wrong:
                assert 'speling >= 14 minuten' in r['harde_eisen']
                if t==9:
                    return dict(action='done',index=0,x=0,y=0,value='',answer='Zeewind begint om 19.13 uur, dus je hebt 12 minuten speling.')
                if t==10:
                    assert '12 minuten' in r['herstelroute'] and '14 minuten' in r['herstelroute']
                    # Even a plausible verbal correction must not leave the
                    # wrong detail open and mark the task as complete.
                    return dict(action='done',index=0,x=0,y=0,value='',answer='Blauwe lucht, 17 minuten speling.')
                if t>10:
                    wanted.extend(['Eén scherm terug','Blauwe lucht'])
                    t-=2
        if changed:wanted.extend(['Eén scherm terug','Blauwe lucht'])
        if t==2:assert r['opties'][0]['type']=='zonder_effect'
        if t<=len(wanted):
            ix=next(o['index'] for o in r['opties'] if o['label']==wanted[t-1])
            return dict(action='choose',index=ix,x=0,y=0,value='',answer='Verder')
        answer='Blauwe lucht 19.28, 18.44 naar 18.55, 16 minuten lopen, 17 minuten speling.' if choice else 'Zeewind 19.13, 18.44 naar 18.55, 6 minuten lopen, 12 minuten speling.'
        if recovery:answer='Zeewind gewijzigd naar 19.03. '+answer
        elif changed:answer='Zeewind gewijzigd naar 19.03. Blauwe lucht 19.24, 18.44 naar 18.55, 17 minuten lopen, 12 minuten speling.'
        return dict(action='done',index=0,x=0,y=0,value='',answer=answer)
def test():
    phone=Phone();start=time.monotonic();total=0
    with tempfile.TemporaryFile() as f,tempfile.TemporaryDirectory() as h:
        session=link.Session(f.fileno(),'b'*32)
        session.trace=trace.Trace(h)
        if recovery:
            class DisconnectOnce(live.PhoneServer if real else ModelFixture):
                attempts=drop=0
                after=set()
                def __init__(self):
                    super().__init__()
                    DisconnectOnce.attempts+=1
                    self.number=DisconnectOnce.attempts
                def ask(self,r,images,cancel):
                    if not DisconnectOnce.drop and phone.active==1 and phone.pages[1]=='list':
                        assert (0,'list') in phone.seen and not phone.fail
                        DisconnectOnce.drop=r['beurt']
                        raise live.TemporaryFailure()
                    if DisconnectOnce.drop:
                        assert self.number>1 and 'speling >= 14 minuten' in r['harde_eisen']
                        assert r['antwoord_op_vraag']['antwoord']==preference
                        DisconnectOnce.after.add((phone.active,phone.pages[phone.active]))
                    return super().ask(r,images,cancel)
            session.brain=live.Brain(DisconnectOnce)
        elif not real:session.brain=live.Brain(ModelFixture)
        def send(kind,**extra):
            op=dict(kind=kind,seq=session.last+1,key=session.key,v=1,**extra)
            link.write_frame(session.fd,0,op);session.process(session.incoming())
            return link.read_frame(session.fd,link.REPLY)
        try:
            assert send('link',client=31,controls=True,capture=True)['kind']=='ready'
            extra={}
            for tick in range(1,24):
                opts,image=phone.view()
                image=image if real else b'\xff\xd8'+image+b'\xff\xd9'
                os.pwrite(session.fd,image,link.MEDIA)
                t=time.monotonic()
                a=send('step',run='e'*32,tick=tick,task=True,goal=goal,apps=apps,current=phone.active,
                       mode='assist',vision=True,options=opts,images=[len(image)],last=phone.last,instant=False,fastView=True,trail=phone.batch(43),**extra)
                extra={}
                total+=time.monotonic()-t
                assert a['kind']=='decision',a.get('answer')
                print(tick,apps[phone.active],a['action'],opts[a['index']-1]['label'] if a['index'] else '',a['answer'],flush=True)
                if choice and tick==1:
                    assert a['action']=='ask' and a.get('reason')=='keuze' and phone.actions==0,a
                    assert re.search(r'speling|minuten',a['answer'],re.I)
                    phone.mark(23);phone.mark(24)
                    extra['clarify']=preference
                    phone.last='De gebruiker heeft de vraag beantwoord. Beoordeel dit scherm opnieuw.'
                    continue
                if a['action']=='done':
                    phone.verify(a)
                    assert send('stop',report='klaar',count=phone.actions,trail=phone.batch(52,36,38))['kind']=='ready'
                    history=session.trace.store.recent()[1][0]
                    assert history['steps']==phone.actions and history['reject']==1 and history['source']==2 and history['gaps']==0
                    assert not any(word in str(history) for word in (*apps,'Zeewind','Blauwe lucht','Veertien',preference))
                    print('Playback checked',history['model'],'model decisions',history['local'],'local',history['max_ms'],'ms slowest')
                    if changed:print('Verified revised time and shuffled result rows')
                    if recovery:
                        assert DisconnectOnce.drop>1 and DisconnectOnce.attempts>=2
                        assert all((i,'list') in DisconnectOnce.after for i in range(3)),DisconnectOnce.after
                        assert any(row[2]==trace.DEC and row[15]==5 for row in history['rows'])
                        print('Verified new model session, all source pages seen again, 14-minute constraint retained')
                    if wrong:
                        assert history['wait']==2 and any(row[2]==trace.DEC and row[15]==8 for row in history['rows'])
                        assert (0,'2') in phone.seen and (0,'1') in phone.seen and phone.actions==9
                        print('Rejected below-limit result and text-only correction, verified actual reselection')
                    print('Verified',phone.actions,'actions',tick,'screens, refusal + detour, 3 apps, winner + 5 values,',
                          round(total,2),'s decisions,',round(time.monotonic()-start,2),'s total');return
                phone.move(a,opts)
            raise AssertionError('No verified result')
        finally:
            session.brain.close()
            if session.trace and session.trace.d is not None:
                session.trace.end(20)
                print('Trace at interruption',trace.mobile(session.trace.store,1),flush=True)
if __name__=='__main__':test()
