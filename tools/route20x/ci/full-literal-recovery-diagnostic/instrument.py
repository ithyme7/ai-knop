"""Log-only exact source anchors on the immutable standalone recovery candidate."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def instrument(src):
    pairs=json.loads((HERE/'anchors.json').read_text())
    if len(pairs)!=13:raise ValueError('unexpected anchor count')
    f=src/'LiveAgent.java';s=f.read_text()
    for before,after in pairs:
        if s.count(before)!=1:raise ValueError('diagnostic anchor mismatch '+before[:65])
        s=s.replace(before,after)
    f.write_text(s)
    (src/'LiteralReplacementDiag.java').write_bytes((HERE/'LiteralReplacementDiag.java').read_bytes())
    return len(pairs)
