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
