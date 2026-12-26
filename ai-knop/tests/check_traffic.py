"""Reproduce the growing context of a long three-app assistant turn."""
from pathlib import Path
import copy,sys,time,json
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import android_runtime as rt
from live_objectives import Objectives
from live_route import CANON
def size(data):return len(rt.parts(data,[],False)[0]['text'].encode())
def check():
    apps=['Noord','Oost','West']
    cert=Objectives()
    cert.items=[dict(app=x,soort='lezen',resultaat='Bepaal de beste route voor '+x) for x in apps]
    cert.finish=apps[-1];cert.proofs=[0,0,0]
    before=after=0
    received=set()
    ledger=rt.EvidenceLedger()
    steps=[]
    calls=0
    overhead=0
    for tick in range(1,151):
        app=apps[(tick//10)%3]
        rows=[dict(index=i+1,type='nav',label=CANON[(i+tick)%len(CANON)]) for i in range(10)]
        if tick>1:
            steps.append(dict(app=app,actie='nav',keuze=CANON[tick%len(CANON)],effect='uitgevoerd'))
        obs=dict(doel='Vergelijk Noord, Oost en West en eindig in West.',actief=app,
            gekozen_apps=apps,modus='Bedienen',beurt=tick,beeld=True,opties=rows,vorige_stap='Een stap verder',
            uitgevoerd=steps[-12:],antwoord_op_vraag=dict(vraag='Welke kleur?',antwoord='Paars'))
        cert.observe(obs)
        if tick in (1,11,21):cert.proofs[(tick-1)//10]=tick
        data={**obs,'resultaatcontrole':dict(doelen=cert.items,bewijs=cert.proofs,eindplek=cert.finish,
              waarnemingen={str(i):entry for i,entry in cert.facts.items()})}
        original=copy.deepcopy(data)
        if 125<=tick<=129:continue # Five local steps never shown to the model.
        calls+=1
        previous=tick-1 if tick!=130 else 124
        start=time.perf_counter_ns()
        new=rt.incremental(data,previous,ledger)
        overhead+=time.perf_counter_ns()-start
        assert data==original
        for key in ('doel','actief','gekozen_apps','modus','beurt','beeld','opties','vorige_stap','antwoord_op_vraag'):
            assert new[key]==data[key]
        brief=new['resultaatcontrole'];full=data['resultaatcontrole']
        assert all(brief[key]==full[key] for key in ('doelen','bewijs','eindplek'))
        shown=brief['waarnemingen']
        if 'geldige_beurten' in brief:
            assert brief['geldige_beurten']==list(cert.facts)
        assert all(str(n) in shown for n in cert.proofs if n)
        assert set(full['waarnemingen'])-set(shown)<=received
        assert all(s in shown for s in {v['app']:k for k,v in full['waarnemingen'].items()}.values())
        assert len(new['uitgevoerd'])>=min(tick-1,tick-previous)
        assert new['uitgevoerd']==steps[-len(new['uitgevoerd']):] or not steps
        # Every omitted row must be the identical, previously sent value.
        assert all(ledger.rows[k]==row for k,row in full['waarnemingen'].items() if k not in shown)
        ledger.record(data,new)
        received.update(shown)
        before+=size(data);after+=size(new)
        if tick>45:
            for field in ('hercontrole','bijsturen','reeks','eerder','herstelroute','niet_uitgevoerd','bezig_met_laden'):
                trigger=dict(data,**{field:True})
                assert rt.incremental(trigger,tick-1,ledger) is trigger
            assert rt.incremental(data,0,ledger) is data and rt.incremental(data,tick-10,ledger) is data
    assert after<before*.7 and len(received)==150
    print('OK • 150 screens, 5 local, 3 pinned sources, full context on recovery • %d to %d bytes (%.1f%% less JSON), %.1f µs mean packing'%(before,after,100*(1-after/before),overhead/(calls*1000)))
if __name__=='__main__':check()

# Changed and previously unseen old observations cannot be compacted just
# because their numeric IDs are older than the last model tool call.
ledger=rt.EvidenceLedger()
facts={str(i):dict(app='Noord',zichtbaar=[str(i)]) for i in range(1,13)}
data=dict(beurt=12,resultaatcontrole=dict(bewijs=[],waarnemingen=facts),uitgevoerd=[])
first=copy.deepcopy(data)
del first['resultaatcontrole']['waarnemingen']['3']
ledger.record(first,first,reset=True)
facts['2']['zichtbaar'].append('Nieuwe exacte waarneming')
delta=rt.incremental(data,11,ledger)
visible=delta['resultaatcontrole']['waarnemingen']
assert '2' in visible and '3' in visible
assert ledger.rows['2']['zichtbaar']==['2']
# Exact overlap of execution history, with an old modified receipt carried
# forward rather than dropped. Reset does not carry evidence across turns.
steps=[dict(actie='nav',keuze=str(i)) for i in range(12)]
data=dict(beurt=12,uitgevoerd=steps,resultaatcontrole=dict(bewijs=[],waarnemingen=facts))
ledger.record(data,data,reset=True)
new=copy.deepcopy(data);new['beurt']=13
new['uitgevoerd']=[*new['uitgevoerd'][1:],dict(actie='nav',keuze='12')]
assert len(rt.incremental(new,12,ledger)['uitgevoerd'])==5
new['uitgevoerd'][0]['keuze']='Aangepaste ontvangst'
assert rt.incremental(new,12,ledger)['uitgevoerd']==new['uitgevoerd']
fresh=rt.EvidenceLedger()
assert rt.incremental(data,11,fresh)['resultaatcontrole']['waarnemingen']==facts
print('OK | never prune unseen/changed evidence, exact history overlap, per-turn reset')

# Immutable owned snapshots of even retransmitted rows need no deep copy;
# mutated evidence and receipts still get an independent new snapshot.
from unittest.mock import patch
ledger=rt.EvidenceLedger()
ledger.record(data,data,reset=True)
with patch('android_runtime.copy.deepcopy',wraps=copy.deepcopy) as clone:
    ledger.record(data,data)
    assert clone.call_count==0
    data['resultaatcontrole']['waarnemingen']['1']['zichtbaar'].append('gewijzigd')
    data['uitgevoerd'][0]['keuze']='andere ontvangst'
    ledger.record(data,data)
    assert clone.call_count==2
    data['resultaatcontrole']['waarnemingen']['1']['zichtbaar'].append('later')
    data['uitgevoerd'][0]['keuze']='later'
    assert ledger.rows['1']['zichtbaar'][-1]=='gewijzigd' and ledger.steps[0]['keuze']=='andere ontvangst'
print('OK | unchanged evidence snapshots reused, changed evidence remains isolated')
