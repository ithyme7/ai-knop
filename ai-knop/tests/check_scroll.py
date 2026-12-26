"""Literal end markers, arbitrary button labels, non-visual list navigation."""
import itertools,sys,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_brain import Brain,LiveError
from live_progress import scroll_target,STALE,REJECTED,NO_EFFECT
from live_supervisor import status

class Model:
    calls=0
    choose=0
    def close(self):pass
    def ask(self,r,images,cancel):
        self.calls+=1
        if self.choose:return dict(action='choose',index=self.choose,x=0,y=0,value='',answer='Ik kijk opnieuw.')
        return status('done','Gevonden.','')
base='Scrol omlaag tot je de knop Zonnewijzer ziet.'
def make(goal=base):
    b=Brain(Model)
    def step(rows,last='',**extra):
        op=dict(run='d'*32,tick=b.tick+1,goal=goal,apps=['Leeszaal'],current=0,mode='assist',
            instant=True,task=True,vision=False,options=rows,seen=[],last=last)
        op.update(extra)
        return b.step(op,[],lambda:False)
    return b,step
def button(text):return dict(type='named',label=text)
down=dict(type='scroll',label='Omlaag')
up=dict(type='scroll',label='Omhoog')
other=dict(type='nav',label='Help')
rng=random.Random(13591)

def run():
    n=0
    for direction,phrase,end,distance in itertools.product((up,down),('Blader','Scrol','Scroll'),
              ('totdat je de knop Zonnewijzer ziet','en stop zodra je de knop ‘Zonnewijzer’ ziet',
               ', stop wanneer de menuoptie Zonnewijzer zichtbaar is'),(0,1,6,9,24)):
        goal=(phrase+' '+direction['label'].lower()+' '+end+'.').replace(' ,',',')
        b,step=make(goal)
        for k in range(distance+1):
            rows=[up,down,other]
            if k==distance:rows.append(button('Zonnewijzer'))
            rng.shuffle(rows)
            out=step(rows,'' if not k else 'Scroll '+direction['label'].lower(),
                # A non-button occurrence of a button label is not sufficient.
                seen=['Zonnewijzer'],advancedScroll=k>0)
            assert out['local'] and b.server.calls==0,(n,k,goal,out,b.task.notes)
            if k==distance:assert out['action']=='done' and 'Zonnewijzer' in out['answer']
            else:assert out['action']=='choose' and rows[out['index']-1]==direction
        b.close();n+=1
    # No proof for an animation or a disappearing source, and no redirection
    # by a model that wants to click a newly visible unrelated button.
    for last,ok in (('Scroll omlaag',False),('Scroll omhoog',True),(STALE,True),
                    (NO_EFFECT,True),(REJECTED,True),('Wacht op de app',True)):
        b,step=make()
        assert step([down,other])['local']
        out=step([down,other],last,advancedScroll=ok)
        assert not out['local'] and out['action']=='wait' and b.server.calls==1,(last,out)
        b.server.choose=2
        out=step([down,other],'Wacht op de app')
        assert out['action']=='wait' and b.server.calls==2
        b.close()
    b,step=make()
    assert step([down])['local']
    for k in range(2,25):assert step([down],'Scroll omlaag',advancedScroll=True)['local']
    out=step([down],'Scroll omlaag',advancedScroll=True)
    assert b.server.calls==1 and not out['local'] and out['action']=='wait'
    b.close()
    for changes in ({'advancedScroll':1},{'advancedScroll':True},{'advancedScroll':'true'}):
        b,step=make()
        try:step([down],**changes)
        except LiveError:pass
        else:raise AssertionError(changes)
    for goal in ['Scrol niet omlaag tot je de knop Zonnewijzer ziet.',
            'Veeg omhoog tot je de knop Zonnewijzer ziet.',
            'Scroll omlaag totdat je de knop Zonnewijzer ziet en tik erop.',
            'Scroll omlaag tot je de knop Zonnewijzer of Help ziet.',
            'Scroll omlaag tot je de knop Zonnewijzer ziet, behalve als het donker is.',
            'Scroll omlaag tot je de knop Zonnewijzer ziet en open deze.',
            'Blader omhoog tot je de knop Zonnewijzer ziet. Gebruik daarna Help.']:
        assert scroll_target(dict(doel=goal,modus='Bedienen',beeld=False,gekozen_apps=['Leeszaal'])) is None
    for fields in ({'eerder':{'vraag':'A'}},{'beeld':True},{'modus':'Meekijken'},{'gekozen_apps':['A','B']}):
        cfg=dict(doel=base,modus='Bedienen',beeld=False,gekozen_apps=['Leeszaal'])
        cfg.update(fields);assert scroll_target(cfg) is None
    print('%d list scenarios • 0–24 proven scrolls in two directions, no overshoot, no auto click, unproven movement re-evaluated'%n)
if __name__=='__main__':run()
