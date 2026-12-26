"""Preserve input semantics and UTF-16 limits for long Android requests."""
from pathlib import Path
import sys,unicodedata

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import brief,model_link,phone

def reference(s,limit,reject_replacement):
    return isinstance(s,str) and bool(s.strip()) and len(s)<=limit and all(
        unicodedata.category(c) not in ('Cc','Cf','Cs','Zl','Zp') and
        (not reject_replacement or c!='\ufffd') for c in s)

for i in range(0x110000):
    char=chr(i)
    assert model_link.valid(char,1)==reference(char,1,False),hex(i)
    assert brief.valid(char)==reference(char,brief.MAX,True),hex(i)
    assert phone.clean(char,1)==(unicodedata.category(char) not in ('Cc','Cf','Cs','Zl','Zp')),hex(i)
for text in ('',' ', 'een lange opdracht 🐦', 'tekst\u00a0met spatie',
             'abc\ufffddef','verborgen\u200bteken','a\nb','x'*100000):
    assert model_link.valid(text,100000)==reference(text,100000,False)
    assert phone.clean(text,100000)==(0<len(text)<=100000 and all(
        unicodedata.category(c) not in ('Cc','Cf','Cs','Zl','Zp') for c in text))
    assert brief.valid(text)==(reference(text,brief.MAX,True) and len(text.encode('utf-16-le','surrogatepass'))<=2*brief.MAX)
assert brief.valid('🐦'*50000)
assert not brief.valid('🐦'*50001)
assert brief.valid('1'*100000)
print('Full Unicode equivalence and 100,000-character input OK')
