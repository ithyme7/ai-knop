"""Verify continued reasoning after Android's direct initial search (synthetic pages only)."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from example_window import screen
import live_brain as live
def main():
 b=live.Brain()
 goal='Zoek in Chrome naar Van Gogh en open het eerste resultaat'
 data=dict(goal=goal,apps=['Chrome'],current=0,mode='assist',run='8'*32)
 results=[('Van Gogh Museum','Collectie'),('Vincent van Gogh','Biografie')]
 options=[dict(type='review',label=label,content=True,rect=[40,(200+n*150)*1000//850,960,(323+n*150)*1000//850])
    for n,(label,_) in enumerate(results)]
 back=dict(type='back',label='Eén scherm terug')
 def step(tick,last,choices,image=None):
    task=dict(data,tick=tick,last=last,instant=image is None,vision=image is not None,canInspect=image is None,options=choices)
    r=b.step(task,[image] if image else [],lambda:False)
    print(tick,r['action'],r['index'],r['answer'],flush=True)
    return r
 try:
    r=step(1,'Zoek ‘Van Gogh’ in Chrome De zoekterm komt voor in de tekst op de pagina.',[back,dict(type='search',label='Zoeken in deze app')])
    assert r['action']=='inspect'
    r=step(2,'Vensterbeeld is nu beschikbaar. Ga verder op dit scherm.',options+[back],screen('Zoekresultaten voor Van Gogh',results))
    assert r['action']=='choose' and r['index']==1
    r=step(3,'Tik op ‘Van Gogh Museum’',[back],screen('Van Gogh Museum',[('Onze collectie','Amsterdam'),('Tentoonstellingen','Ontdek het museum')]))
    assert r['action']=='done'
 finally:b.close()
if __name__=='__main__' and sys.argv[1:]==['--model']:main()
