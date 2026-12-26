"""A new model thread cannot use a screenshot from a previous one as proof."""
from pathlib import Path
import copy,itertools,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live
from live_route import OPENED

class Replacement(live.PhoneServer):
    calls=[]
    serial=0
    def __init__(self):
        super().__init__()
        Replacement.serial+=1
        self.number=Replacement.serial
    def structured(self,r,images,cancel,schema,effort='low'):
        n=r['beurt']
        Replacement.calls.append((self.number,copy.deepcopy(r)))
        assert (len(images)==1)==r['beeld']
        if n==2:raise live.TemporaryFailure()
        choose=n in (1,4)
        obj=dict(action='choose' if choose else 'done',index=2 if choose else 0,
            answer='Verder.' if choose else 'Noord en Zuid verschillen.',
            bewijs={1:[1,0],3:[1,3],4:[0,4],5:[5,4]}[n])
        if n==1:
            obj.update(doelen=[dict(resultaat='Lees de periode',app=name,soort='lezen')
                      for name in r['gekozen_apps']],eindplek='')
        if 'x' in schema['required']:obj.update(x=0,y=0)
        assert set(obj)==set(schema['required'])
        return json.dumps(obj)
def trial(vision,reverse):
    names=['Noord','Zuid'][::(-1 if reverse else 1)]
    b=live.Brain(Replacement)
    first=Replacement.serial+1
    def send(where,last):
        n=b.tick+1
        op=dict(run='c'*32,tick=n,goal='Vergelijk de perioden van Noord en Zuid.',apps=names,
            current=where,mode='assist',vision=vision,task=True,last=last,
            options=[dict(type='nav',label='Week'),dict(type='app',label=names[1-where])])
        return b.step(op,[bytes([n])*32] if vision else [],lambda:False)
    try:
        assert send(0,'')['action']=='choose'
        assert send(1,OPENED)['reason']=='verbinding'
        assert b.server.number==first+1 and b.task.actions==1
        after=send(1,'Wacht op de app')
        state=Replacement.calls[-1][1]
        assert state['uitgevoerd'][-1]['actie']=='app' and state['herstelroute']
        if not vision:
            assert after['action']=='done' and b.server.objectives.proofs==[1,3];return
        assert after['action']=='wait',('lost image accepted',narrow(after),b.server.objectives.proofs)
        assert b.server.objectives.proofs==[0,3]
        assert '1' not in state['resultaatcontrole']['waarnemingen']
        assert names[0] in b.task.open
        assert send(1,'Wacht op de app')['action']=='choose'
        assert send(0,OPENED)['action']=='done'
        assert not b.task.open and b.server.objectives.proofs==[5,4]
    finally:b.close()
def narrow(answer):return answer['action'],answer.get('reason')
if __name__=='__main__':
    for a,b in itertools.product((False,True),repeat=2):trial(a,b)
    print('OK • 4 reconnection comparisons, rejected stale image proof, fresh revisit, accessible labels and confirmed action retained')
