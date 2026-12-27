"""Exact fixed-category diagnostic anchored on verified combined source."""
import json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def instrument(src):
    groups=json.loads((HERE/'anchors.json').read_text())
    codes=json.loads((HERE/'codes.json').read_text())
    if set(groups)!={'LiveAgent.java','LiteralProofRecovery.java','LiteralPrefixMemory.java'} or sum(map(len,groups.values()))!=55:
        raise ValueError('unexpected anchor set')
    if len(codes)!=78 or len(set(codes))!=78 or any(not re.fullmatch(r'[a-z_]+',c) for c in codes):raise ValueError('unexpected categories')
    java=(HERE/'RouteStateDiag.java').read_text()
    if any(('"'+c+'"') not in java for c in codes):raise ValueError('category mismatch')
    for name,pairs in groups.items():
        p=src/name;s=p.read_text()
        for before,after in pairs:
            if s.count(before)!=1:raise ValueError('diagnostic anchor mismatch '+name+' '+before[:65])
            s=s.replace(before,after)
        p.write_text(s)
    target=src/'RouteStateDiag.java'
    if target.exists():raise ValueError('unexpected existing diagnostic source')
    target.write_text(java)
    return sum(map(len,groups.values()))
