"""Independent arithmetic, protocol and untrusted result tests, no model."""
import sys,json,time,itertools,random,statistics as st
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live, live_rank as rank,android_runtime as rt
from live_draft_route import OPENED
def rule(goal):
    r=rank.Ranking.parse(goal)
    assert r,goal
    return r
sample=('Vergelijk vier modellen. Kies uit de modellen met een gewicht van maximaal 1600 gram '
        'en een hoogte van minstens 145 cm het grootste draagvermogen. Bij gelijk draagvermogen '
        'wint het lichtste model. Schrijf de naam, hoogte in cm, gewicht in gram en draagvermogen in kg.')
correct='Aster is 148 cm hoog, weegt 1350 gram en draagt 8 kg.'
wrong='Lumen is 151 cm hoog, weegt 1540 gram en draagt 8 kg.'
rows=['Parel|1710 g|165 cm|9 kg','Aster|1350 g|148 cm|8 kg','Lumen|1540 g|151 cm|8 kg','Ceder|900 g|144 cm|10 kg']
r=rule(sample)
assert r.columns==('gewicht','hoogte','draagvermogen')
assert r.required==r.columns
for perm in itertools.permutations(rows):
    assert not r.issue(list(perm),correct,True)
    assert r.issue(list(perm),wrong,True)==rank.BAD_RANK
    assert r.issue(list(perm),correct.replace('Aster','Ceder'),True)==rank.BAD_RANK
    assert r.issue(list(perm),correct.replace('Aster','Parel'),True)==rank.BAD_RANK
for change in [correct.replace('1350','1540'),correct.replace('148 cm','148 m'),
               correct.replace('8 kg','8 g'),correct.replace('1350 gram','8 kg').replace('draagt 8 kg','draagt 1350 gram'),
               'Aster','Lumen en Aster',correct.replace('148','151')]:
    assert r.issue(rows,change,True),change
for valid in [correct.replace('1350 gram','1,35 kg'),correct.replace('1350 gram','1.350 gram'),
              correct.replace('148 cm','1,48 m'),correct.replace('draagt 8 kg','draagt 8000 g'),
              'Aster\nHoogte 148 cm\nGewicht 1350 gram\nDraagvermogen 8 kg']:
    assert not r.issue(rows,valid,True),valid
for bad in [None,True,[],rows[1:],rows+[rows[0]],rows[:3]+[rows[0]],rows[:3]+[None],rows[:3]+[1],
            ['A'*4000]*4,[x.replace(' cm','') for x in rows],[x.replace(' kg',' km') for x in rows],
            [x.replace(' g','| g') for x in rows],['Aster\n|1200 g|150 cm|10 kg']+rows[1:],
            [x.replace('1350 g','1.35') for x in rows],[x.replace('1350 g','1e3 kg') for x in rows]]:
    assert r.issue(bad,correct,True)==rank.BAD_ROWS
for unsupported in [sample.replace('vier','alle'),sample.replace('vier','dertien'),sample.replace('vier','een'),
        sample.replace('vier modellen','vier jaar'),sample.replace('Kies','Kies niet'),
        sample.replace('Kies','Kies liever'),sample.replace('gelijk draagvermogen','gelijke hoogte'),
        sample.replace('lichtste','mooiste'),sample.replace('lichtste','goedkoopste'),
        sample.replace('lichtste','beste'),sample+' Of kies een andere.',sample.replace('naam','kleur'),
        sample.replace('gewicht van ','iets van '),sample+' Tenzij het regent.',
        'Open het hoogste gebouw', 'Vergelijk 3 routes, selecteer de laagste reistijd en geef de naam.']:
    assert rank.Ranking.parse(unsupported) is None,unsupported

g=('Vergelijk 3 ritten. Kies bij een reistijd van minder dan 60 minuten de kortste loopafstand. '
   'Bij gelijke stand wint de kortste reistijd. Geef de naam en de loopafstand.')
a=rule(g)
values=['Vliet|45 min|300 m','Strand|60 min|50 m','Boom|2400 sec|0,3 km']
assert a.winners(a.table(values))=={'boom'}
assert not a.issue(values,'Boom met 300 meter loopafstand.',False)
assert a.issue(values,'Vliet met 300 meter loopafstand.',False)
assert a.issue(values,'Boom met 3 km loopafstand.',False)
b=rule(g.replace('60 minuten','10 minuten'))
assert not b.issue(values,'Geen enkele optie voldoet.',False)
assert b.issue(values,'Geen enkele optie voldoet.',True)
assert b.issue(values,'Strand',False)
# Independent task generator, shuffle, strict and inclusive limits, units,
# ties, missing values, numeric ids and a name-only answer.
rng=random.Random(30129)
clock=[];many=0
for count in range(2,13):
    book=rule(f'Vergelijk {count} boeken. Kies bij minstens 30 pagina’s en maximaal 500 gram gewicht het hoogste aantal punten. Geef de naam.'.replace('het hoogste aantal punten','de meeste punten'))
    assert book.columns==('pagina’s','gewicht','punten')
    for case in range(100):
        data={f'Titel {i+1}':(rng.randrange(27,35),rng.randrange(493,507),rng.randrange(7,11)) for i in range(count)}
        ok={k:v[-1] for k,v in data.items() if v[0]>=30 and v[1]<=500}
        expect={k.casefold() for k,v in ok.items() if v==max(ok.values())}
        options=[f'{k}|{x} pagina’s|{y} g|{z} punten' for k,(x,y,z) in data.items()]
        rng.shuffle(options)
        result=book.winners(book.table(options))
        assert result==expect
        for key in data:
            t=time.perf_counter_ns()
            error=book.issue(options,key,True)
            clock.append((time.perf_counter_ns()-t)/1e6)
            assert bool(error)==(key.lower() not in expect),(key,error)
        many+=1
print('Ranking •',many,'shuffled tables,',len(clock),'candidate checks, median %.4f ms, p95 %.4f ms'%(st.median(clock),sorted(clock)[int(len(clock)*.95)]))


# The tool schema is task-scoped. The model cannot add its own rule, other
# fields, extra actions or change the allowed Android indexes.
app=['Reader','Notities']
machine=rt.AndroidTurn(True,app,True)
for schema in [machine.specs[0]['inputSchema'],machine.final]:
    assert rank.FIELD in schema['required'] and schema['properties'][rank.FIELD]==rank.SCHEMA
for machine in [rt.AndroidTurn(True,app),rt.AndroidTurn(False,app,True)]:
    assert rank.FIELD not in machine.specs[0]['inputSchema']['properties']
    assert rank.FIELD not in machine.final['properties']
obs=dict(beurt=3,beeld=True,modus='Bedienen',opties=[dict(index=1,type='nav',label='Menu')])
base=live.response_schema(obs)
full=live.response_schema(obs);full['properties'][rank.FIELD]=rank.SCHEMA
out=dict(beurt=3,action='ask',answer='Welke bedoel je?',doelen=[],eindplek='',bewijs=[],x=0,y=0,blokkade='keuze')
def refused(d,s):
    try:rt.unpack(d,obs,s,False)
    except live.LiveError:return True
    return False
assert refused(out,full)
assert refused(dict(out,meetrijen=rows),base)
for val in (rows*4,rows+[False],None,'',{},['a'*201]):
    assert refused(dict(out,meetrijen=val),full),val
assert json.loads(rt.unpack(dict(out,meetrijen=rows),obs,full,False))[rank.FIELD]==rows

class Sim(live.PhoneServer):
    data=rows
    note=correct
    finish_only=False
    def structured(self,req,images,cancel,schema,effort='low'):
        current=req['beurt']
        assert req['rekencontrole']['aantal']==4
        assert rank.FIELD in schema['required']
        d=dict(index=1,action='choose',x=0,y=0,answer='Verder',
               bewijs=[0 if current==1 else 2,0],meetrijen=[])
        if 'doelen' in schema['properties']:
            d['doelen']=[dict(resultaat='Modellen vergelijken',app='Reader',soort='lezen'),
                dict(resultaat='Nieuwe notitie invullen',app='Notities',soort='invoeren')]
            d['eindplek']='Notities'
        if 'na_openen' in schema['properties']:
            d['na_openen']='Nieuwe notitie' if current==2 and not self.finish_only else ''
        if 'value' in schema['properties']:
            d['value']=self.note if d.get('na_openen') or current>=4 else ''
            if d['value']:d['meetrijen']=self.data
        return json.dumps(d)

def simulate(b,i,stop=False):
    goal=sample.replace('vier modellen','vier modellen in Reader').replace('Schrijf de naam',
        'Maak in Notities een nieuwe notitie. Schrijf in het tekstvak de naam')
    op=dict(run='c'*32,goal=goal,apps=app,tick=i,current=int(i>2),mode='assist',
            vision=True,fastView=True,ahead=True,task=True,draftRoute=1,instant=False)
    opts=[[dict(type='nav',label='Overzicht')],[dict(type='app',label='Notities')],
          [dict(type='compose',label='Nieuwe notitie')],[dict(type='write',label='Leeg tekstveld')]][i-1]
    op.update(options=opts,last=['','Tik op ‘Overzicht’',OPENED,'Tik op ‘Nieuwe notitie’'][i-1])
    reply=b.step(op,[bytes([i])],lambda:stop)
    if reply:
        assert rank.FIELD not in reply and 'Parel' not in str(reply)
        assert not any(word in str(b.diagnostics()) for word in ('Lumen','Aster','Parel','gewicht'))
    return reply
for manual in (False,True):
    for content,measurements,expected in [(wrong,rows,False),(correct,rows,True),(correct,[],False),
            (correct,rows[:-1],False),(correct.replace('8 kg','6 kg'),rows,False)]:
        b=live.Brain(Sim);reply=simulate(b,1)
        assert reply['action']=='choose'
        b.server.note=content;b.server.data=measurements;b.server.finish_only=manual
        reply=simulate(b,2)
        if not manual and not expected:
            assert reply['action']=='wait' and not b.server.ahead and not reply['value'],reply
        else:
            assert reply['action']=='choose' and not reply['value']
            assert bool(b.server.ahead)==(not manual)
            assert simulate(b,3)['action']=='choose'
            last=simulate(b,4)
            assert last['action']==('choose' if expected else 'wait'),last
            assert last['value']==(correct if expected else '')
        if not expected:assert b.server.math_reason
        b.close();assert b.server is None
print('Ranking • staged or direct write, wrong tie, invalid rows, swapped units and scope verified')


def grid_comparisons():
    rng=random.Random(4377)
    duration=[]
    for case in range(1200):
        size=rng.randint(8,78)
        source=list(zip(rng.sample(range(100,999),size),rng.sample(range(-100,300),size),
                        [rng.randint(-10,30) for _ in range(size)]))
        bound=rng.randint(-8,26)
        high=bool(case&1);second=bool(case&2)
        candidates=[r for r in source if (r[2]>=bound if case&4 else r[2]<=bound)]
        entries=[' '.join(map(str,row)) for row in source]
        entries.insert(1,entries[0])  # repeated viewport boundary
        formula=dict(rijen=entries,sleutel=1,volgorde=[-2 if high else 2],
                     filters=['3'+('>=' if case&4 else '<=')+str(bound)])
        i=1+int(second)
        start=time.perf_counter_ns()
        template='[[n]] en [[som:2]]'
        if len(candidates)>=i:template+=' [[%d:1]]'%i
        answer=rank.calculate([formula],template)
        duration.append((time.perf_counter_ns()-start)/1000000)
        expected=f'{len(candidates)} en {sum(r[1] for r in candidates)}'
        if len(candidates)>=i:expected+=' '+str(sorted(candidates,key=lambda v:v[1],reverse=high)[i-1][0])
        assert answer==expected
    print('Local aggregation • 1200 generated tables, independent sort/count/sum; median %.3f ms'%st.median(duration))
    g=dict(rijen=['12 2','14 2','16 1'],filters=[],sleutel=1,volgorde=[-2])
    stats=[]
    assert rank.calculate([g],'[[1:2]]',stats)=='2'
    assert stats==[3,3,2,0,3,0,0,1,0]
    assert rank.calculate([dict(g,filters=['2=1'])],'keuze 1, [[som:1]] / [[n]]',stats)=='keuze 1, 16 / 1'
    assert stats==[3,3,2,1,1,1,1,0,1]
    assert rank.calculate([dict(g,volgorde=[-2,-1])],'[[1:1]]')=='14'
    for bad in [None,True,[g,g],[{}],[g],[dict(g,sleutel=True)], [dict(g,rijen=['01 1'])],
                [dict(g,rijen=['1 2','1 4'])], [dict(g,rijen=['1 2','3'])], [dict(g,rijen=['1 1']*97)],
                [dict(g,rijen=['1 -9e88'])],[dict(g,volgorde=[1,-1])],[dict(g,volgorde=[False])],
                [dict(g,filters=['3>1'])],[dict(g,filters=['(1+2)*3'])],[dict(g,filters=['1==1'])]]:
        try:rank.calculate(bad,'[[1:1]]')
        except ValueError:pass
        else:raise AssertionError(bad)
    endpoint=rt.AndroidTurn(True,['Lezer'],grid=True)
    assert rank.GRID not in endpoint.specs[0]['inputSchema']['properties']
    assert rank.GRID not in rt.AndroidTurn(True,['Lezer','Andere'],grid=True).final['properties']
    assert rank.GRID not in rt.AndroidTurn(False,['Lezer'],grid=True).final['properties']
    form=rt.obj(dict(rt.FINISH['properties'],action=dict(type='string',enum=['done','ask'])))
    args=dict(action='done',beurt=2,answer='[[n]]',doelen=[],bewijs=[2],eindplek='',blokkade='',x=0,y=0,rekentabel=[g])
    obs=dict(gekozen_apps=['Lezer'],actief='Lezer',beeld=True,beurt=2)
    result=json.loads(endpoint.finish(args,obs,form))
    assert result['answer']=='3' and result['bewijs']==[2] and endpoint.calculated and 'rekentabel' not in result
    for data,screen in ((args,dict(obs,actief='Ander')),(args,dict(obs,beeld=False)),
                        (dict(args,action='ask'),obs),(dict(args,action='choose'),obs),
                        (dict(args,beurt=1),obs),(dict(args,rekentabel=[]),obs),
                        (dict(args,answer='[[n]][[4:2]]'),obs)):
        try:endpoint.finish(data,screen,form)
        except live.LiveError:pass
        else:raise AssertionError('Invalid arithmetic scope')
        assert not endpoint.calculated
    short=dict(args,rekentabel=[dict(g,rijen=['@'])])
    for source,scope,request in ((None,obs,short),([],obs,short),(['1 2'],dict(obs,beeld=False),short),
                                 (['1 2'],dict(obs,actief='Ander'),short),(['1 2'],obs,dict(short,action='ask')),
                                 (['1 2'],obs,dict(args,rekentabel=[dict(g,rijen=['@','2 3'])]))):
        try:endpoint.finish(request,scope,form,source)
        except live.LiveError:pass
        else:raise AssertionError('No implicit use of local readings')
    result=json.loads(endpoint.finish(short,obs,form,['1 2','2 3','1 2']))
    assert result['answer']=='2' and result['bewijs']==[2] and endpoint.grid_hint=='digits'
    assert short['rekentabel'][0]['rijen']==['@']
    assert json.loads(endpoint.finish(args,obs,form,['1 2']))['answer']=='3' and endpoint.grid_hint=='hint'
grid_comparisons()

def digit_groups():
    import live_digits as d
    from unittest.mock import patch
    # Draw strips with spacing and polarity variations. No phone, files or
    # native JPEG decoder required for the layout checks.
    def picture(dark=False,bad=-1,*,gap=False,clip=0,wide=False,count=4):
        w,h=160,204
        buf=bytearray(w*h)
        for i in range(count):
            for j,digit in enumerate((2,4,0)):
                pattern=d.masks()[digit][1].to_bytes(160,'big')
                for k,bit in enumerate(pattern):
                    if gap and i==1 and j==2 and k//10==9:continue
                    if bit and bad!=i:
                        y=14+48*i+2*(k//10)
                        width=3 if wide and j==2 and i==2 else 2
                        x=15+48*j+width*(k%10)
                        for a in range(2):
                            for b in range(width):buf[(y+a)*w+x+b]=255
            if bad==i:
                for k in range(32):buf[w*(14+48*i+k)+41]=255
        if clip:buf[:clip*w]=bytes(clip*w)
        return d.layout(w,h,buf if dark else bytearray(255-x for x in buf))
    page=picture()
    assert page and picture(True)==page and not picture(bad=2)
    assert not picture(bad=0) and not picture(bad=3)
    assert d.combine([page]*3)==['2 4 0']*12 and not d.combine([page,None,page])
    assert not d.combine([page,page,((1,),page[1])])
    # A clipped row, disconnected mark or ambiguous circular letter
    # must not silently become a shorter list or a guessed integer.
    for polarity in (True,False):
        assert not picture(polarity,gap=True)
        assert not picture(polarity,wide=True)
        assert not picture(polarity,clip=40)
        shorter=picture(polarity,count=3)
        assert shorter and not d.combine([page,shorter,page])
    assert not d.read(b'no image')
    server=type('Server',(),{'check_time':lambda self:None})()
    start=dict(actief='Boek',gekozen_apps=['Boek'],doel='Tabel 3',beeld=True,beurt=1)
    final=dict(start,beurt=3,schermdelen={'volgorde':[2,3]})
    for change in ({},{'beurt':2},{'doel':'ander'},{'beeld':False},{'actief':'Ander'},
                   {'gekozen_apps':['Boek','Ander']},{'schermdelen':{'volgorde':[3,2]}}):
        t=rt.AndroidTurn(True,['Boek'],grid=True)
        t.initial_brief=start['doel'];t.pending=(77,1)
        with patch.object(d,'read',return_value=page):
            t.begin_grid(start,[b'jpg'])
            result=t.grid_rows(server,dict(final,**change),[b'a',b'b'])
            assert bool(result)==(not change)
            assert not t.grid_rows(server,final,[b'a',b'b'])  # single use
    for attr in ('sync_history','declined','recover'):
        t.first_grid=page
        setattr(t,attr,True)
        assert not t.grid_rows(server,final,[b'a',b'b']) and not t.first_grid
        setattr(t,attr,False)
digit_groups()
