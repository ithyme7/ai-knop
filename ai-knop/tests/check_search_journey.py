"""Real Codex with a local, generated app. Nothing is read from the phone screen."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from example_window import screen
import live_brain as live

def run(scoped=False):
    goal='Zoek in Boekenkast naar wind en kijk welk boek de minste pagina’s heeft. Wie schreef dat?'
    if scoped:goal+=' Open de detailpagina van het juiste resultaat. Wijzig geen instellingen.'
    books=[('De hoge toren','232 bladzijden'),('Stille wind','98 bladzijden'),('De blauwe zee','110 bladzijden')]
    titles=[dict(type='review',label=name,rect=[40,(200+n*150)*1000//850,960,(323+n*150)*1000//850],content=True)
            for n,(name,_) in enumerate(books)]
    pages=[screen('Zoekresultaten voor wind',books),screen('Stille wind',[('Schrijver','Yara Spek'),('Omvang','98 bladzijden')])]
    back=dict(type='back',label='Eén scherm terug')
    stages=[[dict(type='nav',label='Zoeken'),back],[dict(type='input',label='Leeg zoekveld')],[back],titles+[back],[back]]
    brain=live.Brain()
    last='';stage=0
    try:
        for tick in range(1,9):
            op=dict(goal=goal,task=scoped,apps=['Boekenkast'],current=0,mode='assist',vision=stage>=3,instant=stage<3,
                    canInspect=stage<3,run='7'*32,tick=tick,last=last,options=stages[stage])
            t=time.monotonic()
            result=brain.step(op,[] if stage<3 else [pages[stage-3]],lambda:False)
            action=result['action'];idx=result['index']
            print('Stage',stage,round(time.monotonic()-t,2),action,idx,result.get('browse'),result['answer'],flush=True)
            if action=='wait':last='Wacht op de app';continue
            if stage==0:
                assert action=='choose' and idx==1
                last='Tik op ‘Zoeken’'
            elif stage==1:
                assert action=='choose' and idx==1 and result['value'].casefold()=='wind',result
                last='Vul ‘'+result['value']+'’ in het lege zoekveld in De zoekterm komt voor in de tekst op de pagina.'
            elif stage==2:
                assert action=='inspect'
                assert brain.progress.trail[-1]['effect']=='zoekterm op pagina'
                last='Vensterbeeld is nu beschikbaar. Ga verder op dit scherm. De zoekterm komt voor in de tekst op de pagina.'
            elif stage==3:
                assert action=='choose' and idx==2
                last='Tik op ‘Stille wind’'
            else:
                assert action=='done' and 'yara spek' in result['answer'].casefold()
                assert brain.server.tools.turns==1 and brain.server.tools.requests>=4
                if scoped:
                    completed,total=brain.server.objectives.counts()
                    assert completed==total>0 and brain.task.open_detail=='Boekenkast'
                print('One Codex turn with',brain.server.tools.requests,'tool calls')
                break
            stage+=1
        else:raise AssertionError('No verified result')
    finally:brain.close()

if __name__=='__main__':
    if sys.argv[1:] not in (['--model'],['--model','--scoped']):
        raise SystemExit('Gebruik --model om alleen de gegenereerde proef te delen.')
    run('--scoped' in sys.argv)
