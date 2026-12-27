"""Only categorical log anchors in a temporary standalone candidate source copy."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def instrument(src):
    edits=json.loads((HERE/'anchors.json').read_text())
    if set(edits)!={'LiveAgent.java','LiveScreen.java','LiteralDestination.java'}:raise ValueError('unexpected diagnostic files')
    n=0
    for name,pairs in edits.items():
        f=src/name;s=f.read_text()
        for before,after in pairs:
            count=2 if before.startswith('LiteralDestination.same(first.literalWindow') else 1
            if s.count(before)!=count:raise ValueError('diagnostic anchor mismatch '+name+' '+before[:65])
            s=s.replace(before,after);n+=count
        f.write_text(s)
    if n!=24:raise ValueError('diagnostic anchor count')
    (src/'LiteralDiagnostic.java').write_bytes((HERE/'LiteralDiagnostic.java').read_bytes())
    return n
