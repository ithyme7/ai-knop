#!/usr/bin/env python3
"""Use the existing explicit control prefix for the already proven local read grammar."""
import hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
REFERENCE='8d3951eb39923b4637059d4185ec9ba7738da81ab39a9d8e48049e54d9f337d0'
def digest(src):
    inputs=sorted(list(src.glob('*.java'))+[src/'AndroidManifest.xml']+[p for p in (src/'res').rglob('*') if p.is_file()])
    if not inputs or not all(p.is_file() and not p.is_symlink() for p in inputs):raise ValueError('not exact source')
    paths={str(p.relative_to(src)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    return hashlib.sha256(json.dumps(paths,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
EDITS=[
 ('''        boolean exactEntry=ExactSubmissionGate.fresh(command,value!=null&&value.equals(s),
            c.direct(),ModelLink.live(),c.stopReady(),c.mode==WRITE,c.live.active(),c.closing)&&
            !c.task.active()&&!liveInput&&c.live.localExactGoal(s);''','''        String innerRead=ExactControlRead.inner(s);
        String exactGoal=innerRead!=null&&ExactViewportRead.explicitCommand(innerRead)?innerRead:s;
        boolean exactEntry=ExactSubmissionGate.fresh(command,value!=null&&value.equals(s),
            c.direct(),ModelLink.live(),c.stopReady(),c.mode==WRITE,c.live.active(),c.closing)&&
            !c.task.active()&&!liveInput&&c.live.localExactGoal(exactGoal);'''),
 ('''            c.draft=s;c.typed=true;
            if(experimentalLane==CombinedLane.EXACT)c.livePanel.requestExact(s);
            else c.livePanel.requestLiteral(s);''','''            c.draft=experimentalLane==CombinedLane.EXACT?exactGoal:s;c.typed=true;
            if(experimentalLane==CombinedLane.EXACT)c.livePanel.requestExact(exactGoal);
            else c.livePanel.requestLiteral(s);''')]
def mutate(src):
    if digest(src)!=REFERENCE:raise ValueError('unexpected pre-change source')
    p=src/'Companion.java';s=p.read_text()
    for old,new in EDITS:
        if s.count(old)!=1:raise ValueError('anchor mismatch: '+old[:60])
        s=s.replace(old,new)
    target=src/'ExactControlRead.java'
    if target.exists():raise ValueError('unexpected control source')
    p.write_text(s);target.write_bytes((HERE/target.name).read_bytes())
    return digest(src)
if __name__=='__main__':print(mutate(Path(sys.argv[1])))
