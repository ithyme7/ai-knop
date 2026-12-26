"""Opt-in model check, using two artificial player windows only."""
import sys,time
from pathlib import Path
if '--model' not in sys.argv:sys.exit(0)
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_brain import Brain
from example_window import screen
task=Brain()
base=dict(run='6'*32,goal='Pauzeer de video in Podiumgids en controleer of hij op pauze staat.',
          apps=['Podiumgids'],current=0,mode='assist',vision=True,instant=False)
try:
    for n in (1,2):
        buttons=['Menu','Pauzeren' if n==1 else 'Afspelen','Volledig scherm']
        frame=screen('De voorstelling speelt' if n==1 else 'De voorstelling is gepauzeerd',
            [(x,'') for x in buttons])
        choices=[dict(type='nav',label=x,rect=[40,(200+i*150)*1000//850,960,(323+i*150)*1000//850])
                 for i,x in enumerate(buttons)]
        t=time.monotonic()
        result=task.step(dict(base,tick=n,options=choices,last='' if n==1 else 'Tik op ‘Pauzeren’'),[frame],lambda:False)
        print(n,result['action'],result['index'],round(time.monotonic()-t,2),result['answer'],flush=True)
        if n==1:assert result['action']=='choose' and result['index']==2
        else:assert result['action']=='done'
finally:task.close()
