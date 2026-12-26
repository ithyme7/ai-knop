"""Synthetic hot-path and protocol regressions; no device or model."""
import sys, json, os, tempfile, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/ ".local/share/ai"))
import live_route as route, live_brain as live, model_link as link

assert route.norm('  Open MENU   ') == 'open menu'
assert route.norm('‘Video’s’') == "video's"
assert route.norm('“Één”') == '“één”'

assert set(route.LABELS.values()) == route.CANON
assert "Video's" in route.CANON and "video's" not in route.CANON

with tempfile.TemporaryFile() as f:
    session=link.Session(f.fileno(),'c'*32)
    session.client=31
    msg=dict(v=1,key=session.key,seq=1,kind='step',tick=1)
    link.write_frame(session.fd,0,msg)
    first=session.incoming();first['tick']=99
    assert session.incoming()==msg
    session.last=1
    assert session.incoming()=={}
    link.write_frame(session.fd,0,dict(msg,seq=2,kind='stop'))
    assert session.incoming()['kind']=='stop'
    session.last=2
    assert session.incoming()=={}

with tempfile.TemporaryFile() as f:
    session=link.Session(f.fileno(),'c'*32)
    session._incoming_raw=b'private synthetic input';session._incoming_seq=1
    session.closed=True;session.loop()
    assert session._incoming_raw is None and session._incoming_seq==0
