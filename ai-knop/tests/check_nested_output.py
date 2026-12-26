"""Model-provided JSON is untrusted even after authenticated transport."""
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_pages as pages,note_writer as notes,live_brain as live
malformed='['*2000+'0'+']'*2000
reader=object.__new__(pages.Reader)
reader.samples=1;reader.frames=[b'fake'];reader.notes=[];reader.rotated=False
class Host:
    def structured(self,*a):return malformed
assert reader.digest({'doel':'Lees','actief':'Boek'},Host(),lambda:False,False) is None
import android_runtime as rt
screen=dict(beurt=1,beeld=False,modus='Bedienen',opties=[])
class EndHost:
    thread='thread'
    def rpc(self,*a):return {'turn':{'id':'turn'}}
    def check_time(self):pass
    def read(self,phone=False):return next(self.events)
    events=iter([
        {'method':'item/completed','params':{'threadId':'thread','turnId':'turn','item':{'type':'agentMessage','text':malformed}}},
        {'method':'turn/completed','params':{'threadId':'thread','turn':{'id':'turn','status':'completed'}}}
    ])
try:
    with patch('android_runtime.json.loads',side_effect=RecursionError):
        rt.AndroidTurn(True).step(EndHost(),screen,[],live.response_schema(screen),'low')
except live.InvalidSelection:pass
else:raise AssertionError
print('OK | malformed deeply nested model completion rejected as typed invalid selection')
