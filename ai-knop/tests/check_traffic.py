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
        new=rt.incremental(data,previous)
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
        received.update(shown)
        before+=size(data);after+=size(new)
        if tick>45:
            for field in ('hercontrole','bijsturen','reeks','eerder','herstelroute','niet_uitgevoerd','bezig_met_laden'):
                trigger=dict(data,**{field:True})
                assert rt.incremental(trigger,tick-1) is trigger
            assert rt.incremental(data,0) is data and rt.incremental(data,tick-10) is data
    assert after<before*.7 and len(received)==150
    print('OK • 150 screens, 5 local, 3 pinned sources, full context on recovery • %d to %d bytes (%.1f%% less JSON), %.1f µs mean packing'%(before,after,100*(1-after/before),overhead/(calls*1000)))
if __name__=='__main__':check()
