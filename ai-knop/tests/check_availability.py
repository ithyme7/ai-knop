"""Changing availability reports never run a task or carry screen data."""
from pathlib import Path
import tempfile,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m
with tempfile.TemporaryFile() as f:
 s=m.Session(f.fileno(),'c'*32)
 def call(kind,**extra):
    o=dict(v=1,key=s.key,seq=s.last+1,kind=kind,**extra)
    m.write_frame(s.fd,0,o);s.process(o)
    r=m.read_frame(s.fd,m.REPLY)
    assert r['seq']==o['seq']
    return r
 assert call('link',client=24,controls=False,capture=False)['availability']==1
 s.previous={'inline':'5'*32,'turns':[]}
 for on,cap in ((True,True),(False,False),(True,False)):
    assert call('availability',controls=on,capture=cap)['kind']=='ready'
    assert s.previous['inline']=='5'*32 and not s.brain.active and s.writer.p is None
 for data in (dict(controls=False,capture=True),dict(controls=1,capture=False),dict(controls=True,capture=True,images=[120])):
    assert call('availability',**data)['kind']=='error'
 assert call('stop')['kind']=='ready'
 print('OK live controls state, no model, no screen, same thread')
