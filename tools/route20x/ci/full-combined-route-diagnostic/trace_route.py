"""Parse only closed-category own-PID trace lines; never retain raw process logs."""
from pathlib import Path
import json,re
CODES=frozenset(json.loads((Path(__file__).resolve().parents[2]/'combined-route-diagnostic/codes.json').read_text()))
if len(CODES)!=78:raise ValueError('diagnostic code manifest drift')
LINE=re.compile(r'^[IVDW]/RouteStateDiag\(\s*([1-9][0-9]*)\): RS ([1-9][0-9]{0,18}) ([a-z_]+)\s*$')
def trace(raw,pid,lower,upper):
    if type(lower) is not int or type(upper) is not int or not 0<lower<=upper or not re.fullmatch(r'[1-9][0-9]*',str(pid)):
        raise ValueError('bad trace bound')
    events=[];count=0
    for line in raw.splitlines():
        if 'RouteStateDiag(' not in line:continue
        m=LINE.fullmatch(line)
        if not m or m[1]!=str(pid) or m[3] not in CODES:raise ValueError('unexpected diagnostic category or process')
        count+=1
        if count>4096:raise ValueError('diagnostic event cap exceeded')
        at=int(m[2])
        if lower<=at<=upper:events.append(dict(elapsed_ns=at,category=m[3]))
    return sorted(events,key=lambda e:e['elapsed_ns'])
