"""Verify the recovery controller against optimistic and interrupted models."""
from pathlib import Path
import tempfile,sys,json,time,contextlib,io,runpy,os
from unittest.mock import patch
src=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(src/'.local/share/ai'))
import live_brain as live,model_link as link
from live_route import OPENED
from live_progress import FIELD,PROOF,NO_EFFECT,REJECTED,STALE,receipt
from live_supervisor import status
from android_runtime import AndroidTurn,DEFAULTS
def nav(label):return dict(type='nav',label=label)
def app(label):return dict(type='app',label=label)
def move(index):return dict(action='choose',index=index,x=0,y=0,value='',answer='Volgende stap')
def end():return status('done','Klaar','')
def ask(reason='route'):return status('ask','Welke kleur?' if reason=='keuze' else 'Neem dit over.',reason)
class Mock(live.Server):
    answers=[]
    seen=[]
    opened=0
    def __init__(self):
        super().__init__()
        Mock.opened+=1
    def ask(self,r,images,cancel):
        self.seen.append(r)
        a=self.answers.pop(0)
        if isinstance(a,Exception):raise a
        return dict(a)
class Trial:
    def __init__(self,*answers,goal='Zoek in Atlas naar wolken en open het eerste resultaat.',apps=('Atlas',)):
        Mock.seen=[];Mock.answers=list(answers);Mock.opened=0
        self.b=live.Brain(Mock);self.op=dict(run='a'*32,goal=goal,apps=list(apps),mode='assist',vision=False,task=True)
    def step(self,expected,items=None,last='',current=0,cancel=lambda:False,**kw):
        op=dict(self.op,tick=self.b.tick+1,options=items if items is not None else [nav('Menu')],last=last,current=current)
        op.update(kw)
        a=self.b.step(op,[b'image'] if op['vision'] else [],cancel)
        assert (a and a['action'])==expected,(a,expected)
        return a
def deny(fn):
    try:fn()
    except live.LiveError:return
    raise AssertionError('Mismatched or untrusted message accepted')
for why in ('veiligheid','toegang','keuze'):
    x=Trial(ask(why))
    assert x.step('ask',canInspect=True)['reason']==why
    assert len(Mock.seen)==1
x=Trial(ask('keuze'),move(1),goal='Welke kleur en welk menu?')
x.step('ask')
x.step('choose',clarify='Blauw')
assert Mock.seen[-1]['antwoord_op_vraag']==dict(vraag='Welke kleur?',antwoord='Blauw')
assert Mock.seen[0]['doel']==Mock.seen[-1]['doel']
for bad in ('', 'code 123456','https://verboden','x'*121):
    x=Trial(ask('keuze'))
    x.step('ask');deny(lambda:x.step('',clarify=bad))
x=Trial(move(1));deny(lambda:x.step('',clarify='Zelf doorgegeven'))
x=Trial(ask('keuze'));x.step('ask');deny(lambda:x.step('',clarify='Blauw',apps=['Andere app']))
x=Trial(ask('route'),move(1),end(),move(1),end())
x.step('inspect',canInspect=True)
x.step('choose',vision=True)
x.step('wait',items=[nav('Details')],last=receipt('nav','Menu','','Atlas'),vision=True)
x.step('choose',items=[nav('Details')],last='Wacht op de app',vision=True)
x.step('done',items=[nav('Overzicht')],last=receipt('nav','Details','','Atlas'),vision=True)
x=Trial(ask('route'),move(1),end(),goal='Tik op Menu')
x.step('wait')
x.step('choose');assert 'herstelroute' in Mock.seen[-1]
x.step('done',items=[nav('Details')],last=receipt('nav','Menu','','Atlas'))
x=Trial(*[ask('route') for _ in range(3)])
for action in ('wait','wait','ask'):x.step(action)
assert Mock.opened==1
x=Trial(*[live.TemporaryFailure() for _ in range(3)])
for action in ('wait','wait','ask'):assert x.step(action)['reason']=='verbinding'
assert Mock.opened==3
# Give STOP precedence over a local deadline and distinguish a lost pipe.
probe=live.Server()
probe.until=0
probe.cancel=lambda:True
try:probe.check_time()
except live.Interrupted:pass
else:raise AssertionError('STOP lost to deadline')
probe.cancel=lambda:False
try:probe.check_time()
except live.ModelDeadline:pass
else:raise AssertionError('Local timeout not classified')
x=Trial(live.ModelDeadline(),BrokenPipeError(),live.ModelDeadline())
assert 'duurde te lang' in x.step('wait')['answer'] and x.b.diagnostics()[2]==15
assert x.step('wait')['reason']=='verbinding' and x.b.diagnostics()[2]==5
assert 'tijdig antwoord' in x.step('ask')['answer'] and Mock.opened==3
x=Trial(move(1),live.ModelDeadline(),move(1),end(),goal='Vind de juiste weergave')
x.step('choose')
x.step('wait',[nav('Weergave')],'Tik op ‘Menu’')
assert x.b.diagnostics()[2]==15
x.step('choose',[nav('Weergave')],'Wacht op de app')
assert Mock.opened==2 and Mock.seen[-1]['uitgevoerd'][0]['keuze']=='Menu'
assert 'niet op tijd' in Mock.seen[-1]['herstelroute'] and x.b.diagnostics()[2]!=15
x.step('done',[nav('Thema')],'Tik op ‘Weergave’')
x=Trial(move(1),live.TemporaryFailure(),move(1),end(),goal='Vind de juiste weergave')
x.step('choose')
x.step('wait',[nav('Weergave')],'Tik op ‘Menu’')
x.step('choose',[nav('Weergave')],'Wacht op de app')
assert Mock.opened==2 and Mock.seen[-1]['uitgevoerd'][0]['keuze']=='Menu' and 'herstelroute' in Mock.seen[-1]
x.step('done',[nav('Thema')],'Tik op ‘Weergave’')
x=Trial(live.LiveError('Consent refused'))
deny(lambda:x.step(''));assert Mock.opened==1
x=Trial(move(1));x.step(None,cancel=lambda:True);assert x.b.active is None and not Mock.seen
x=Trial(*[end() for _ in range(3)],apps=['Noord','Zuid'],goal='Vergelijk Noord en Zuid. Eindig in Noord.')
x.step('wait',[nav('Week'),app('Zuid')]);x.step('wait',[nav('Week'),app('Noord')],OPENED,1)
x.step('done',[nav('Week'),app('Zuid')],OPENED)
x=Trial(end(),goal='Zoek in Atlas naar wolken.')
x.step('inspect',last='Zoek ‘wolken’ in Atlas '+FIELD,canInspect=True)
x=Trial(end(),end(),end(),goal='Tik op Menu')
for what in ('wait','wait','ask'):x.step(what)
for failure in (NO_EFFECT,STALE,REJECTED):
    x=Trial(move(1),end(),move(2),goal='Tik op Menu')
    x.step('choose');x.step('wait',last=failure)
    x.step('choose',[nav('Menu'),nav('Meer opties')],'Wacht op de app')
x=Trial(move(1),move(1),goal='Tik op Menu')
x.step('choose');deny(lambda:x.step('choose',task=False))
x=Trial(move(1),move(1))
x.step('choose');x.b.until=time.monotonic()-1;deny(lambda:x.step('choose'))
print('OK • fresh choices, protected requests, bounded repairs, temporary model outages, cancellation and false completion')
def session(test):
    with tempfile.TemporaryFile() as f:
        s=link.Session(f.fileno(),'b'*32)
        def send(kind,**extra):
            op=dict(kind=kind,seq=s.last+1,key=s.key,v=1,**extra)
            link.write_frame(s.fd,0,op)
            s.process(s.incoming());return link.read_frame(s.fd,link.REPLY)
        try:
            assert send('link',client=29,controls=True,capture=True)['kind']=='ready'
            test(s,send)
        finally:s.brain.close()
def ongoing(s,send):
    trial=Trial(move(1),move(1));s.brain=trial.b
    op=dict(trial.op,current=0,options=[nav('Menu')],images=[])
    assert send('step',tick=1,last='',**op)['kind']=='decision'
    s.until=time.monotonic()-1
    assert not s.ended()
    op['options']=[nav('Details')]
    assert send('step',tick=2,last='Tik op ‘Menu’',**op)['kind']=='decision'
    assert send('stop',report='gestopt',count=2)['kind']=='ready'
    assert s.ended() and not s.brain.active
def unrelated(s,send):
    trial=Trial(move(1),move(1));s.brain=trial.b
    op=dict(trial.op,current=0,options=[nav('Menu')],images=[],tick=1,last='')
    assert send('step',**op)['kind']=='decision'
    s.until=time.monotonic()-1
    send('step',**dict(op,run='d'*32))
    assert s.closed and len(Mock.seen)==1
with contextlib.redirect_stdout(io.StringIO()):
    session(ongoing);session(unrelated)
print('OK • existing task lease ends on STOP and refuses fresh tasks on expired link')
def metrics(s,send):
    phases=[20,200,140,130,1420,701,803,1504,400,80,10,602]
    perf=[sum(phases),1,3,*phases[2:5]]
    def record(values):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            send('stop',report='klaar',count=100000,phases=values,perf=perf)
        return out.getvalue().splitlines()
    actual=record(phases)
    assert 'Live • tijden ' in actual[0] and '100000' in actual[-1]
    details=runpy.run_path(str(src/'.local/bin/ai-live'))['details']
    text='\n'.join(details(actual))
    for label in ('100000 acties','Stap bevestigen  701 ms','Beeld toestaan  803 ms','Gepauzeerd  1,50 s',
                  'Scherm lezen  140 ms','Herstel  400 ms','Wachten op antwoord  602 ms'):
        assert label in text,(label,text)
    for bad in (phases+[0],phases[:-1],None,['geheime tekst']+phases[1:],[True]+phases[1:],
                [phases[0]-1]+phases[1:],phases[:2]+[139,131]+phases[4:]):
        lines=record(bad)
        assert 'geheime tekst' not in str(lines) and 'tijden ' not in str(lines)
    for code,label in [(1,'Stap bevestigen'),(2,'Beeld toestaan'),(3,'Gepauzeerd'),(4,'Keuze nodig'),(5,'Android bezig')]:
        assert details(actual+['Live • fase '+str(code)])[0]==label
    assert 'Beslissing' in details(['Live • beslissing 100001'])[0]
    assert 'Klaar' in details(actual+['Live • fase 0'])[0]
    assert 'Herstel' not in str(details(actual+['Live • fase 5','Live • gestopt • stappen 0']))
session(metrics)
print('OK • private phase and total validation, no free text in metrics')

# A label is not an executed action. Opening and typing require Android proof.
def typed_plan():
    plan=live.Objectives();plan.typed=True
    plan.items=[dict(resultaat='Bekijk het resultaat',app='Atlas',soort='openen')]
    return plan
r=dict(actief='Atlas',opties=[dict(index=1,type='nav',label='Menu')],beurt=1,vorige_stap='',beeld=False)
plan=typed_plan();plan.observe(r)
assert not plan.supports(plan.items[0],1)
plan.facts[1]['actie_niet_bevestigd']=True
assert not plan.supports(plan.items[0],1)
plan.observe(dict(r,beurt=2));plan.facts[2]['navigatie']=2
assert plan.supports(plan.items[0],2)
assert not plan.supports(dict(plan.items[0],soort='invoeren'),2)
assert not plan.supports(dict(plan.items[0],soort='zoeken'),2)
plan.facts[2].update(zoekactie=2,resultaat_zichtbaar=True)
assert plan.supports(dict(plan.items[0],soort='zoeken'),2)
for short in ('Lees de route in Maps en schrijf de reistijd in Notities.',
              'Lees dit scherm en maak een nieuwe notitie.',
              'Bekijk in Maps de route. Zet de reistijd in Notities.'):
    assert live.draft_goal(short)
    for k,item in [('compose','Nieuwe notitie'),('write','Leeg tekstveld')]:
        option=dict(type=k,label=item)
        act=dict(move(1),value='Een korte tekst' if k=='write' else '')
        x=Trial(act,move(2),move(2),act,goal=short,apps=['Maps','Notities'])
        items=[option,app('Maps')]
        assert x.step('wait',items,current=1)['reason']=='controle'
        assert x.step('choose',items,'Wacht op de app',1)['index']==2
        assert x.step('choose',[nav('Kaart'),app('Notities')],OPENED,0)['index']==2
        assert x.step('choose',items,OPENED,1)['index']==1
print('OK • source required before opening a note or typing, including a reference to the current screen')
x=Trial(end(),goal='Schrijf in Notities een kort concept',apps=['Notities'])
x.step('wait',[dict(type='write',label='Leeg tekstveld')])
for kind,label in [('write','Leeg tekstveld'),('compose','Nieuwe notitie')]:
    proposed=dict(move(1),value='Een korte tekst' if kind=='write' else '')
    x=Trial(proposed,move(2),proposed,goal='Maak in Notities een notitie en schrijf een korte zin.',apps=['Atlas','Notities'])
    editor=dict(type=kind,label=label)
    assert x.step('wait',[editor,app('Notities')])['reason']=='controle'
    assert x.step('choose',[editor,app('Notities')],'Wacht op de app')['index']==2
    assert x.step('choose',[editor,app('Atlas')],OPENED,1)['index']==1
x=Trial(live.InvalidSelection(),move(1),end(),goal='Tik op Menu')
assert x.step('wait')['reason']=='herstel'
x.step('choose');x.step('done',items=[nav('Details')],last=receipt('nav','Menu','','Atlas'))
assert Mock.opened==1
x=Trial(end(),goal='Tik op Menu')
x.step('wait',seen=['Menu'])
print('OK • action evidence, no false insertion, invalid action discarded and new observed index accepted')

# Delays and a replan must not erase a field which has not produced a result.
x=Trial(move(1),end(),end(),end(),goal='Zoek in Atlas naar wolken.')
x.step('choose',[nav('Zoeken')])
empty=[dict(type='input',label='Leeg zoekveld')]
x.step('wait',empty,receipt('nav','Zoeken','','Atlas'))
x.step('wait',empty,'Wacht op de app')
assert 'zoekresultaten' in str(Mock.seen[-1]['nog_te_controleren'])
x.step('done',[nav('Zoekresultaten')],'Wacht op de app '+PROOF[0])
x=Trial(move(1),end(),goal='Tik op Zoeken')
x.step('choose',[nav('Zoeken')]);x.step('done',empty,receipt('nav','Zoeken','','Atlas'))
x=Trial(end(),end(),end(),goal='Zoek in Atlas naar wolken.')
x.step('wait',last='Zoek ‘wolken’ in Atlas '+FIELD)
x.step('wait',last='Wacht op de app')
x.step('done',last='Wacht op de app '+PROOF[0])
x=Trial(move(1),end(),goal='Open het eerste resultaat.')
x.step('choose',[dict(type='review',label='Pictogram')],vision=True)
x.step('wait',[nav('Menu')],last=receipt('review','Pictogram','','Atlas'),vision=True)
for why in ['route','keuze']:
    takeover=status('ask','Nu ben jij aan zet. Tik zelf op de knop.',why)
    x=Trial(takeover,move(1),end(),goal='Tik op Menu')
    x.step('wait');x.step('choose')
    x.step('done',[nav('Details')],receipt('nav','Menu','','Atlas'))
x=Trial(ask('keuze'),status('ask','Welke dag?','keuze'),move(1),goal='Welke kleur en welk menu?')
x.step('ask');x.step('ask',clarify='Blauw');x.step('choose',clarify='Vrijdag')
assert Mock.seen[-1]['eerdere_keuzes'][0]['antwoord']=='Blauw'
assert Mock.seen[-1]['antwoord_op_vraag']['antwoord']=='Vrijdag'
print('OK • search receipts across waits, real content, two choices and no premature handover')

class Lead(live.PhoneServer):
    def structured(self,req,images,cancel,schema,effort='low'):
        d=dict(action='choose',index=2,x=0,y=0,answer='Volgende bron',bewijs=[1,0])
        if 'doelen' in schema['properties']:
            d['doelen']=[dict(resultaat='Controleer '+name,app=name,soort='lezen') for name in ['Noord','Zuid']]
            d['eindplek']=''
        if 'na_openen' in schema['properties']:d['na_openen']='enige ingang' if req['beurt']==1 else ''
        if req['beurt']>1:d.update(action='wait',index=0,answer='Even controleren')
        return json.dumps(d)
def cross(local=True,**changes):
    b=live.Brain(Lead)
    base=dict(run='6'*32,goal='Vergelijk Noord en Zuid en bereken de beste tijd.',mode='assist',
              vision=True,fastView=True,task=True,apps=['Noord','Zuid'],ahead=True)
    try:
        a=b.step(dict(base,tick=1,last='',current=0,options=[nav('Menu'),app('Zuid')]),[b'1'],lambda:False)
        assert not a['local'] and a['action']=='choose' and a['index']==2
        op=dict(base,tick=2,last=OPENED,current=1,options=[app('Noord'),nav('Kaart')])
        a=b.step(dict(op,**changes),[b'2'],lambda:False)
        assert a['local']==local,(changes,a)
        if local:assert a['action']=='choose' and a['index']==2
        else:assert a['action']=='wait'
    finally:b.close()
cross()
cross(False,fastView=False)
cross(False,last=STALE)
cross(False,current=0)
cross(False,options=[app('Noord'),nav('Kaart'),nav('Kaart')])
cross(False,options=[app('Noord'),nav('Kaart'),nav('Info')])
cross(False,options=[app('Noord'),nav('Instellingen')])
cross(False,options=[app('Noord'),nav('Kaart'),dict(type='review',label='Aanpassen')])
print('OK • next app requires positive receipt, exact scope and a single structural entry')

# One inert literal answer can be used after the planner has actually read
# that answer. Its prediction never authorizes switching to a new app.
import live_ahead
class AnswerLead(live.PhoneServer):
    def ask(self,r,images,cancel):
        if r['beurt']==1:return status('ask','Wil je vijf of veertien minuten?','keuze')
        return super().ask(r,images,cancel)
    def structured(self,r,images,cancel,schema,effort='low'):
        assert r['antwoord_op_vraag']['antwoord']
        output=dict(action='choose',index=2,x=0,y=0,answer='Volgende bron',bewijs=[2,0])
        if 'doelen' in schema['properties']:
            output['doelen']=[dict(resultaat='Lees '+a,app=a,soort='lezen') for a in ('Noord','Zuid')]
            output['eindplek']=''
        if 'na_openen' in schema['properties']:output['na_openen']='enige ingang' if r['beurt']==2 else ''
        if r['beurt']>2:output.update(action='wait',index=0,answer='Controleren')
        return json.dumps(output)
def answered(ans,local,changed=False,**kw):
    b=live.Brain(AnswerLead)
    base=dict(run='6'*32,goal='Vergelijk Noord en Zuid. Vraag eerst of het vijf of veertien minuten mag duren.',
              mode='assist',vision=True,fastView=True,task=True,apps=['Noord','Zuid'],ahead=True)
    first=dict(base,current=0,options=[nav('Menu'),app('Zuid')])
    try:
        assert b.step(dict(first,tick=1,last=''),[b'1'],lambda:False)['action']=='ask'
        r=b.step(dict(first,tick=2,last='Antwoord gegeven.',clarify=ans),[b'1'],lambda:False)
        assert r['action']=='choose' and r['index']==2
        if changed:b.task.answer='Vijf'
        follow=dict(base,tick=3,last=OPENED,current=1,options=[nav('Kaart'),app('Noord')])
        r=b.step(dict(follow,**kw),[b'2'],lambda:False)
        assert r['local']==local,(ans,kw,r)
        if local:assert r['index']==1
    finally:b.close()
answered('Veertien minuten',True)
answered('Veertien minuten',False,True)
answered('Veertien minuten',False,last=NO_EFFECT)
answered('Veertien minuten',False,loading=True)
answered('Veertien minuten',False,options=[nav('Kaart'),nav('Kaart'),app('Noord')])
answered('Veertien minuten',False,fastView=False)
for value in ['Nee','nu stoppen','Later','Vijf zonder kaart','Niet de kaart','Open Zuid','Noord','Zuid','anderhalf']:
    answered(value,False)
print('OK • forecast only follows the same answered literal choice, never changed, extra or pending instructions')
