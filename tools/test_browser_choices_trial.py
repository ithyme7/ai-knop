"""Simulated page coverage and one-shot reply faults. Never launch Codex."""
from unittest.mock import patch
import json
from browser_choices_trial import grade,live,TrialServer

data=[('Pier',38),('Zilt',17),('Wind',21),('Bonte Bocht',12)]
expected=[data[3],data[1],data[2]]
answer='Bonte Bocht €12 per dag, Zilt €17 per dag, Wind €21 per dag'
steps=[(1,0,'choose'),(2,2,'choose'),(3,3,'choose')]
for pos in (2,3):
    path=steps+[(4,pos,'done')]
    assert grade(data,expected,answer,path)
    assert grade(data,expected[::-1],'Wind 21 Zilt 17 Bonte Bocht 12',path)
    for wrong in ('Zilt 17 Zilt 17 Wind 21','Wind 21 Zilt 17 Bonte Bocht 12',
                  'Bonte Bocht Zilt Wind 12 17 21','Bonte Bocht 17 Zilt 12 Wind 21',
                  'Bonte Bocht 12 Zilt 17 Windstil 21',answer+' Pier 38',answer+' Zilt',
                  'Bonte Bocht 12 Zilt 17 Wind 21,59',''):
        assert not grade(data,expected,wrong,path)
assert not grade(data,expected,answer,steps)
assert not grade(data,expected,answer,steps[:2]+[(3,2,'done')])
assert not grade(data,expected,answer,[])
for fault in ('empty','length','format'):
    t=TrialServer(fault)
    for tick,action in enumerate(('choose','wait','done','done'),1):
        source=dict(action=action,answer=answer,index=0,bewijs=[2,3])
        with patch.object(live.PhoneServer,'structured',return_value=json.dumps(source)):
            out=json.loads(t.structured({'beurt':tick},[],lambda:False,{}))
        if tick==3:
            assert t.injected==3 and not live.valid(out['answer'],live.FINAL_UNITS)
            out['answer']=answer
        assert out==source
    t.close()
print('Browser fixtures • earlier tab, both pages, paired values, both orders, one-shot format faults')
