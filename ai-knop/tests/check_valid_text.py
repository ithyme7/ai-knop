"""The faster text check must preserve the existing Unicode policy."""
from pathlib import Path
import sys,unicodedata

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_brain import valid

def reference(s,n,empty=False):
    return isinstance(s,str) and (empty or bool(s.strip())) and len(s)<=n and not any(
        unicodedata.category(c) in ('Cc','Cs','Cf','Zl','Zp') or c=='\ufffd' for c in s)

for i in range(0x110000):
    char=chr(i)
    assert valid(char,1,True)==reference(char,1,True),hex(i)
for text in ('',' ', 'een lange opdracht 🐦', 'tekst\u00a0met spatie',
             'abc\ufffddef','verborgen\u200bteken','a\nb','x'*100000):
    for empty in (False,True):
        for limit in (0,1,len(text),len(text)+1):
            assert valid(text,limit,empty)==reference(text,limit,empty),(text[:30],empty,limit)
print('Full Unicode equivalence and long text OK')
