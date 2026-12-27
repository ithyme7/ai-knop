"""Offline status and fast launch checks. Never open an Android activity."""
import runpy
from pathlib import Path
src=Path(__file__).resolve().parents[2]
a=runpy.run_path(str(src/'.local/bin/ai-live'))
quick=a['opens_locally'];details=a['details']
for text in ['open insta','open rekenmachine','Zoek op YouTube naar origami','Open Google Maps en zoek naar Utrecht','zoek in Maps naar Eiffeltoren']:
    assert quick(text),text
for text in ['Zoek op YouTube naar origami en scroll tot je een kraan ziet','open termux','open ai-knop','open niet insta','zoek in Maps naar Utrecht. Wat zie je daar?','zoek in Maps naar wachtwoord','open YouTube en ga naar Help','hoe open ik insta']:
    assert not quick(text),text
t=details(['Live • beurt 1 • 2984 ms • model','Live • beurt 2 • 0 ms • lokaal',
   'Live • 3517 ms • model 1× • scans 8× 61 ms • beeld 0 ms • antwoorden 3019 ms',
   'Live • proef-gelukt • stappen 2'])
assert '2 acties' in t[0] and '3,52 s' in t[1] and t[2].endswith('1') and t[-1].endswith('61 ms'),t
t=details(['Live • 593 ms • model 0× • scans 8× 30 ms • beeld 0 ms • antwoorden 47 ms','Live • proef-gelukt • stappen 2'])
assert '593 ms' in t[1] and t[2].endswith('0'),t
assert 'onverwacht' not in str(details(['Live • onverwacht']))
steps=['Live • beurt 1 • 2000 ms • model','Live • deeldoelen 1/3']
assert 'Deeldoelen 1/3' in details(steps)
assert 'Deeldoelen 1/3' in details(steps,(25,4))
assert 'Deeldoelen' not in str(details(steps+['Live • beurt 1 • 24 ms • lokaal']))
perf='Live • 2431 ms • model 1× • scans 8× 30 ms • beeld 0 ms • antwoorden 2000 ms'
assert 'Deeldoelen' not in str(details(steps+[perf,'Live • klaar • stappen 1']))
assert 'Deeldoelen 3/3' in details(steps+['Live • deeldoelen 3/3',perf,'Live • klaar • stappen 2'])
for status in ('keten-gelukt','proef-gelukt','kleurproef-gelukt','omweg-gelukt'):
    done='Live • '+status+' • stappen 2'
    assert 'Deeldoelen' not in str(details(steps+[perf,done]))
    assert 'Deeldoelen 3/3' in details(steps+['Live • deeldoelen 3/3',perf,done])
assert 'Deeldoelen 1/3' in details(steps+[perf,'Live • proef-gestopt • stappen 2'])
offline='Live • Bediening uit • vensterbeeld uit'
online='Live • Bediening aan • vensterbeeld beschikbaar'
assert 'Bediening staat uit' in details([offline])[0]
assert 'Bediening staat uit' in details([online,offline])[0]
assert 'Bediening staat uit' not in str(details([offline,online]))
assert 'Bediening uit' in details([online,offline],(24,4))[0]
assert 'Klaar voor' not in str(details([offline]))
assert 'Bediening staat uit' not in str(details([offline,'Live • beurt 1 • 2000 ms • model']))
lines=['Live • beurt 1 • 1 ms • lokaal','Live • beurt 2 • 1800 ms • model','Live • bijgestuurd • beurt 2']
assert 'Bijgestuurd  1×' in details(lines)
lines+=['Live • 2537 ms • model 1× • scans 8× 61 ms • beeld 0 ms • antwoorden 1852 ms','Live • klaar • stappen 2']
assert 'Bijgestuurd  1×' in details(lines)
assert 'Bijgestuurd' not in str(details(lines+['Live • beurt 1 • 1 ms • lokaal']))
lines[-1]='Live • omweg-gelukt • stappen 3'
assert 'Omweg gelukt' in details(lines)[0] and '3 acties' in details(lines)[0] and 'Bijgestuurd  1×' in details(lines)
print('Shortcuts + scope + live status OK')
