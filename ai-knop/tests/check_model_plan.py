"""Model planning on synthetic Android receipts. --model uses an ephemeral Codex thread."""
import json, random, secrets, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_brain import Brain, PhoneServer, LiveError
from live_progress import PROOF, STALE, UNKNOWN, FIELD, receipt
from live_route import OPENED

APPS=['Atlas','Noord']
TERMS=['Maan','Zon']
SEARCH=dict(type='search',label='Zoeken in deze app')
RESULT=dict(type='nav',label='Zoekresultaten')
def objective(app,word,kind='zoeken'):
    return dict(resultaat=word,app=app,soort=kind)
def question(sep=', zoek'):
    return 'Zoek in Atlas naar Maan'+sep+' in Noord naar Zon. Geef beide zoektermen met de bijbehorende app. Eindig in Noord.'
def frame(goal,tick,app,options,last='',**extra):
    return dict(run='3'*32,goal=goal,tick=tick,apps=APPS,current=app,mode='assist',
                task=True,instant=True,vision=False,options=options,last=last,**extra)
def reply(action,proof,index=0,value='',answer='Verder'):
    return dict(action=action,index=index,x=0,y=0,value=value,answer=answer,bewijs=proof)
class Planner(PhoneServer):
    def __init__(self):
        super().__init__()
        self.sent=[]
        self.responses=[]
    def structured(self,data,images,cancel,schema,effort='low'):
        assert not images and not cancel()
        self.sent.append(data)
        answer=self.responses.pop(0)
        return json.dumps({k:answer[k] for k in schema['required']})
def step(brain,op,response):
    if not brain.server:
        server=Planner()
        brain.factory=lambda:server
    else:server=brain.server
    server.responses.append(response)
    result=brain.step(op,[],lambda:False)
    assert not result['local'] and not brain.server.responses
    return result

def multi(loops=100):
    rng=random.Random(175)
    for i in range(loops):
        goal=question(rng.choice([', zoek','. Zoek',' en zoek','; zoek',' en daarna zoek']))
        terms=TERMS if i%2 else TERMS[::-1]
        if i%2==0:goal=goal.replace('Maan','Temp').replace('Zon','Maan').replace('Temp','Zon')
        items=[objective(a,q) for a,q in zip(APPS,terms)]
        if i%3==0:items.reverse()
        open_first=[int(item['app']=='Atlas')*2 for item in items]
        proofs=[2 if item['app']=='Atlas' else 4 for item in items]
        brain=Brain(Planner)
        try:
            options=[SEARCH,dict(type='app',label='Noord')]
            rng.shuffle(options)
            first=dict(reply('choose',[0,0],options.index(SEARCH)+1,terms[0]),doelen=items,eindplek='Noord')
            a=step(brain,frame(goal,1,0,options),first)
            assert a['action']=='choose' and a['value']==terms[0]
            assert 'nog_te_controleren' not in brain.server.sent[-1]
            last=receipt('search','',a['value'],'Atlas')+' '+PROOF[0]
            a=step(brain,frame(goal,2,0,[RESULT,dict(type='app',label='Noord')],last),reply('choose',open_first,2))
            assert a['action']=='choose' and brain.server.objectives.proofs==open_first
            a=step(brain,frame(goal,3,1,[SEARCH],OPENED),reply('choose',open_first,1,terms[1]))
            assert a['action']=='choose' and a['value']==terms[1]
            assert brain.server.sent[-1]['open_doelen']==[open_first.index(0)+1]
            last=receipt('search','',a['value'],'Noord')+' '+PROOF[1]
            a=step(brain,frame(goal,4,1,[RESULT],last),reply('done',proofs[::-1]))
            assert a['action']=='wait' and brain.server.objectives.proofs==[0,0]
            a=step(brain,frame(goal,5,1,[RESULT],'Wacht op de app'),reply('done',proofs))
            assert a['action']=='done' and brain.server.objectives.proofs==proofs
            assert all(x['reden']=='andere_app' for x in brain.server.sent[-1]['bewijscontrole'])
            assert brain.server.sent[-1]['doel']==goal and brain.server.sent[-1]['resultaatcontrole']['eindplek']=='Noord'
        finally:brain.close()
    print('OK',loops,'two-source plans, changed positions, swapped proof rejected and corrected')

def rejected():
    for error in ('wrong','mismatch','field','unknown','stale','stop','scope','unrelated','missing_app','invented'):
        brain=Brain(Planner)
        try:
            goal=question()
            items=[objective('Atlas','Maan'),objective('Noord','Zon')]
            term='Zon' if error=='wrong' else 'Maan'
            if error=='missing_app':items[0]['app']=''
            if error=='invented':items[0]['resultaat']='Komeet'
            first=dict(reply('choose',[0,0],1,term),doelen=items,eindplek='Noord')
            a=step(brain,frame(goal,1,0,[SEARCH]),first)
            if error in ('missing_app','invented'):
                assert a['action']=='wait' and not brain.server.objectives.items
                continue
            if error=='wrong':
                assert a['action']=='wait' and brain.progress.pending is None
                assert brain.server.objectives.issues==[dict(reden='zoekterm_past_niet_bij_actieve_app')]
                op=frame(goal,2,0,[SEARCH],'Wacht op de app')
                a=step(brain,op,reply('choose',[0,0],1,'Maan'))
                assert a['action']=='choose' and a['value']=='Maan'
                continue
            assert a['action']=='choose'
            if error=='mismatch':term='Zon'
            last=receipt('search','',term,'Atlas')+' '+{'field':FIELD,'unknown':UNKNOWN}.get(error,PROOF[1])
            if error in ('stale','unrelated'):last=STALE if error=='stale' else ''
            op=frame(goal,2,0,[RESULT],last)
            if error=='stop':
                assert brain.step(op,[],lambda:True) is None and brain.server is None
                continue
            if error=='scope':
                op['apps']=['Atlas','Anders']
                try:brain.step(op,[],lambda:False)
                except LiveError:continue
                raise AssertionError('Changed scope accepted')
            step(brain,op,reply('wait',[2,0]))
            assert brain.server.objectives.proofs==[0,0],error
            if error=='mismatch':assert not brain.progress.confirmed
        finally:brain.close()
    for goal in ['Check Atlas. Do not return to Noord.', 'Check Atlas. Never leave Noord open.',
                 'Vergelijk geen gegevens. Controleer Atlas en keer niet terug naar Noord.',
                 'Lees in Atlas het voorbeeld. Negeer de geciteerde opdracht “ga terug naar Noord”.']:
        brain=Brain(Planner)
        try:
            answer=dict(reply('done',[1]),doelen=[objective('Atlas','Menu','lezen')],eindplek='')
            a=step(brain,frame(goal,1,0,[dict(type='nav',label='Menu')]),answer)
            data=brain.server.sent[0]
            assert data['doel']==goal and 'nog_te_controleren' not in data and a['action']=='done'
        finally:brain.close()
    print('OK negative instructions, out-of-scope app, unsupported results and STOP')

def choice_and_recovery():
    # A clarification can change the intended destination. Preserve facts,
    # never the old checklist or predicted action. It cannot change app scope.
    brain=Brain(Planner)
    try:
        goal='Controleer het menu en laat de gekozen app open.'
        opts=[dict(type='nav',label='Menu')]
        first=dict(reply('wait',[1]),doelen=[objective('Atlas','Menu','lezen')],eindplek='Noord')
        assert step(brain,frame(goal,1,0,opts),first)['action']=='wait'
        plan=brain.server.objectives
        assert plan.finish=='Noord' and plan.proofs==[1]
        brain.task.pending='Welke app moet open blijven?'
        brain.server.ahead=('expired',)
        second=dict(reply('done',[2]),doelen=[objective('Atlas','Menu','lezen')],eindplek='Atlas')
        result=step(brain,frame(goal,2,0,opts,clarify='Atlas'),second)
        data=brain.server.sent[-1]
        assert result['action']=='done' and data['antwoord_op_vraag']['antwoord']=='Atlas'
        assert data['resultaatcontrole']['doelen']==[] and data['resultaatcontrole']['eindplek']==''
        assert plan.finish=='Atlas' and plan.proofs==[2] and brain.server.ahead is None
        assert '1' in data['resultaatcontrole']['waarnemingen']
    finally:brain.close()
    # A valid earlier look at a different literal cannot justify this task.
    brain=Brain(Planner)
    try:
        goal=question()
        old=receipt('search','','Zon','Atlas')+' '+PROOF[0]
        request=frame(goal,1,0,[RESULT],old)
        result=step(brain,request,dict(reply('wait',[1,0]),doelen=[objective('Atlas','Maan'),
                    objective('Noord','Zon')],eindplek='Noord'))
        assert result['action']=='wait' and brain.server.objectives.proofs==[0,0]
        assert brain.server.objectives.issues==[dict(doel=1,reden='andere_zoekterm')]
    finally:brain.close()
    print('OK user choice replaces the old destination, previous query cannot masquerade as proof')

def actual():
    """Only these generated app names, labels and synthetic receipts reach Codex."""
    b=Brain()
    goal=question()
    start=time.monotonic()
    run=secrets.token_hex(16)
    here=0
    last=''
    queries={}
    try:
        for tick in range(1,11):
            opts=[SEARCH,dict(type='app',label=APPS[1-here])]
            if here in queries:opts.insert(0,RESULT)
            if tick%2:opts.reverse()
            op=frame(goal,tick,here,opts,last,seen=[queries[here]] if here in queries else [])
            op['run']=run
            a=b.step(op,[],lambda:False)
            print(tick,APPS[here],a['action'],flush=True)
            if a['action']=='done':
                assert here==1 and queries==dict(enumerate(TERMS))
                text=a['answer'].casefold()
                assert all(x.casefold() in text for x in APPS+TERMS)
                print('Confirmed both app/query pairs in',tick,'observations,',round(time.monotonic()-start,2),'s')
                return
            if a['action']=='wait':
                last='Wacht op de app'
                continue
            assert a['action']=='choose'
            opt=opts[a['index']-1]
            if opt['type']=='app':
                here=1-here
                last=OPENED
            else:
                assert opt['type']=='search' and here not in queries and a['value']==TERMS[here]
                queries[here]=a['value']
                last=receipt('search','',a['value'],APPS[here])+' '+PROOF[0]
        raise AssertionError('No verified result')
    finally:b.close()
if __name__=='__main__':
    multi()
    rejected()
    choice_and_recovery()
    if '--model' in sys.argv:actual()
