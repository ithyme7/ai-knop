"""Only exact categorical log anchors on the bounded original-offer preflight APK source."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def instrument(src):
    groups=json.loads((HERE/'anchors.json').read_text())
    if set(groups)!={'LiveAgent.java','LiveScreen.java','LiteralPrefixShape.java'} or sum(map(len,groups.values()))!=43:
        raise ValueError('unexpected anchor set')
    for name,pairs in groups.items():
        f=src/name;s=f.read_text()
        for before,after in pairs:
            if s.count(before)!=1:raise ValueError('diagnostic anchor mismatch '+name+' '+before[:65])
            s=s.replace(before,after)
        f.write_text(s)
    (src/'LiteralPrefixDiag.java').write_bytes((HERE/'LiteralPrefixDiag.java').read_bytes())
    return sum(map(len,groups.values()))
