"""High precision checks for user-supplied bounds. Do not infer vague limits."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_limits import Limits
checks=0
def check(goal,bad,good):
    global checks
    q=Limits(goal)
    assert q.hints(),goal
    for s in bad:
        assert q.conflict(s),(goal,s,q.hints())
        checks+=1
    for s in good:
        assert not q.conflict(s),(goal,s,q.conflict(s))
        checks+=1
check('Kies minstens 14 minuten speling.',
      ['Je hebt 12 minuten speling.', 'Deze optie heeft tien minuten speling.','Speling is 839 seconden.'],
      ['Je hebt veertien minuten speling.','840 seconden speling.', 'Zeewind geeft 12 minuten speling, de winnaar 17 minuten speling.',
       '5 minuten lopen, 19.24 uur aanvang, 15 minuten speling.', 'Geen passende keuze met 12 minuten speling.',
       'Je vroeg minstens 14 minuten speling.','14 minuten lopen, 8 minuten wachttijd.'])
check('Minimaal 1,5 km afstand.',
      ['De afstand is 1499 m.','Afstand van 0,7 km.'],['Afstand is 1,5 km.', '1500 meter afstand.'])
check('Een wachttijd van maximaal 10 minuten.', ['12 minuten wachttijd.','De wachttijd bedraagt 601 seconden.'],['Wachttijd 600 seconden.'])
check('Kies een rit met een reistijd van minder dan 2 uur.',
      ['De reistijd is 2 uur.', '120 minuten reistijd.'],['Reistijd 119 minuten.', 'Vertrek 19.13 uur.'])
check('Ik wil niet meer dan 750 gram gewicht.', ['Gewicht is 0,8 kg.'],['Gewicht is 500 g.'])
check('Een gewicht van maximaal 1600 gram en een hoogte van minstens 145 cm.',
      ['Het statief weegt 1700 gram.', 'Het is 144 cm hoog.', 'Het is 1,44 m hoog en 1,3 kg zwaar.',
       'Het is 148 cm hoog, weegt 1710 gram en heeft een draagvermogen van 8 kg.'],
      ['Het is 148 cm hoog, weegt 1350 gram en heeft een draagvermogen van 8 kg.',
       'Het is 95 cm breed. Een koffer met draagvermogen 9 kg.'])
check('Het statief weegt maximaal 2 kg en is minstens 80 cm hoog.',
      ['Het is 2,1 kg zwaar.','De hoogte is 79 cm.'],['Lengte 20 cm, draagvermogen 20 kg.'])
check('Ik wil een wachttijd van maximaal tien minuten en een loopafstand van minder dan 1 km.',
      ['Je moet 11 minuten wachten.', 'Je moet 1,2 km lopen.'],
      ['Je moet 11 minuten lopen en 8 minuten wachten.','Na 50 meter lopen nog 3 minuten wachten.'])
check('Kies een bestand met hooguit 1 GB bestandsgrootte.', ['1200 MB bestandsgrootte.'],['Bestandsgrootte 1000 MB.'])
check('Minimale eisen. Ten minste vier sterren.', ['3 sterren'],['4 sterren','5 sterren'])
check('Een afstand van maximaal 2 km en minstens 4 minuten marge.', ['1500 m afstand. De marge is 3 minuten.'],
      ['Afstand 1000 m. Marge 300 seconden.'])
check('Ik zoek meer dan twintig plaatsen.', ['20 plaatsen'],['21 plaatsen'])
check('Ik wil ten hoogste 50% lading.', ['Lading 51 procent'],['Lading 50%'])
check('Hoogte≥145cm, gewicht<=1600g.',
      ['Model A is 144 cm hoog.', 'Model B weegt 1,62 kg.'],
      ['Model B is 145 cm hoog en weegt 1,6 kg.','Draagvermogen 2 kg.'])
check('Wachttijd max. 8 min en min 12 minuten speling',
      ['Wachttijd 9 minuten', 'Speling 11 minuten'],
      ['8 minuten wachttijd en 12 minuten speling.'])
check('Gewicht < 1,6 kg en hoogte >145 cm.',
      ['Gewicht 1600 g.', 'Hoogte 145 cm.'],['Gewicht 1,59 kg en hoogte 146 cm.'])
check('Afstand ≤2 km', ['Afstand 2001 m'],['Afstand 2 km'])
for a in ('Veertien minuten','14 minuten','14','veertien','veertien minuten speling',
          '14 min graag','doe maar 14','ik kies voor veertien minuten','graag 14', 'de tweede','de tweede aub'):
    r=Limits('Vergelijk beide routes en houd minstens de door mij gekozen speling aan.')
    assert not r.rules
    r.clarify('Wil je vijf of veertien minuten speling?',a)
    assert r.hints()==['speling >= 14 minuten']
    assert r.conflict('Het begint om 19.13 uur, dus je hebt 12 minuten speling.')
    assert not r.conflict('Het begint om 19.28 uur en je hebt 17 minuten speling.')
    assert not r.conflict('Lopen is 12 minuten, speling is 17 minuten.')
    checks+=5
for a in ('vroeg','twaalf of veertien','12 minuten of iets anders','veertien km','14 km speling','14 minuten extra inhalen',
          'niet de tweede','misschien de eerste','doe maar 5 of 14','14 min, behalve als het regent'):
    r=Limits('Gebruik minimaal de gekozen marge.')
    r.clarify('Wil je een marge van vijf of veertien minuten?',a)
    assert not r.rules,(a,r.hints())
    checks+=1
for q,a,name,expected in [
    ('Wil je 5 min of 14 minuten marge?','de eerste','marge','marge >= 5 minuten'),
    ('Welke marge kies je, 5 of 14 min?','doe maar de tweede','marge','marge >= 14 minuten'),
    ('Kies je 5 of 14 min marge?','2','marge',''),
    ('Hoeveel marge wil je, 5, 10 of 14 minuten?','de tweede','marge',''),
    ('Kies je een marge van 5 minuten of 1 km?','de eerste','marge',''),
    ('Kies je 1 minuut wachttijd of 10 minuten marge?','de eerste','marge',''),
    ('Wil je 5 of 14 minuten marge of 3 haltes?','de tweede','marge',''),
    ('Wil je 5 of 14 minuten marge?','de eerste of de tweede','marge',''),
    ('Wil je liever wandelen of fietsen?','de eerste','marge','')]:
    r=Limits('Kies minstens de gekozen '+name+'.')
    r.clarify(q,a)
    assert r.hints()==([expected] if expected else []),(q,a,r.hints())
    checks+=1
r=Limits('Gebruik maximaal de gekozen afstand.')
r.clarify('Wil je liever wandelen of fietsen?','500 m')
assert not r.rules
r.clarify('Welke afstand wil je?','500 m')
assert r.conflict('De afstand is 0,7 km.')
for question,answer,expected in [
    ('Wil je 5 min of 14 minuten marge?', '14', ['marge >= 14 minuten']),
    ('Wil je 5 seconden of 1 minuut marge?', '5', []),
    ('Wil je 5 min marge of 14 km afstand?', '14', []),
]:
    r=Limits('Kies minstens de gekozen marge.')
    r.clarify(question,answer)
    assert r.hints()==expected,(question,answer,r.hints())
    checks+=1
for s in ('Vraag of ik 5 of 14 minuten wil.', 'Vertrek na 18.30 en kies een half uur later.',
          'Kies bij voorkeur maximaal 25 minuten wachttijd.', 'Het begint om 19.13 uur.',
          'Leg uit hoe ik minstens vijf minuten kan inplannen.', 'De afstand tot de grens is onbekend.',
          'Wacht vier minuten.', 'Open de pagina met 4 sterren.', 'Wacht 12 min 30 seconden in de wachttijd.',
          'Ik heb een wachttijd van tien min 30 seconden.', 'Ik bedoel liever max 5 min wachttijd.',
          'Wachttijd -> 5 min.', 'Hoogte ≈ 145 cm.', 'Afstand <> 5 km.'):
    assert not Limits(s).rules,s
    checks+=1
for n in range(1,151):
    for word,op in [('meer dan',lambda a,b:a>b),('ten hoogste',lambda a,b:a<=b),('minimaal',lambda a,b:a>=b),('minder dan',lambda a,b:a<b)]:
        q=Limits('Ik wil %s %d minuten speling.'%(word,n))
        for m in (n*60-1,n*60,n*60+1):
            assert bool(q.conflict('%d seconden speling.'%m))!=op(m,n*60)
            checks+=1
print('OK •',checks,'quantity checks, four comparisons, unit conversion, choices, ambiguous and unrelated quantities')


# Preserve old normalization, including Unicode word/space semantics, without
# scanning and allocating a growing prefix for every min/max abbreviation.
import live_limits as limits
def reference(s):
    s=s.casefold().replace("'",'’')
    if any(sign in s for sign in '<>≤≥'):s=limits.SYMBOL.sub(lambda m:' '+limits.SPELL[m[0]]+' ',s)
    def expand(m):
        preceding=limits.LEFT_ALIAS.search(m.string[:m.start()])
        if preceding and (preceding[1] in limits.WORDS or preceding[1].isdigit()):return m[0]
        return m[1]+'imaal '
    return ' '.join(limits.SHORT.sub(expand,s).split())
samples=['30 min 5','min. 5','één max 3','x_min 2','__ min 5','２\u00a0min 4','x! min 50','min 1 max 2']
for s in samples+[(' | '.join(samples)+' ')*100]:assert limits.norm(s)==reference(s)
assert limits.norm('; max 5 min 3 '*5000)==('; maximaal 5 min 3 '*5000).strip()
print('OK | large repeated limits normalize with bounded preceding-token scans')

from unittest.mock import patch
limit=limits.Limits('maximaal 5 kg gewicht').rules[0]
with patch('live_limits.quantity',wraps=limits.quantity) as parsed:
    assert not limit.conflict(limits.norm('gewicht 4 kg. '+('gewicht 8 kg. '*4000)))
    assert parsed.call_count==1
assert '9 kg' in limit.conflict(limits.norm('gewicht 6 kg. gewicht 9 kg.'))
print('OK | satisfying quantity short-circuits exactly the old any-match rule, otherwise last conflicting evidence remains')

goal=('liever maximaal 8 kg. ' * 4000)+'gewicht maximaal 5 kg.'
rules=limits.Limits(goal).rules
assert len(rules)==1 and rules[0].shown=='5 kg'
assert not limits.Limits('zonder? bij voorkeur maximaal 4 kg gewicht').rules
assert limits.Limits('voorwerpniet maximaal 4 kg gewicht').rules
print('OK | ignored preference phrases scan only their near prefix on very long goals without misclassifying word suffixes')

# Both static and result-side labels are local phrases. Verify a nearby
# metric still wins after a 100k-character irrelevant prefix and suffix.
background='x '*24000
long_goal=background+'gewicht maximaal 5 kg '+background
assert limits.Limits(long_goal).rules==limits.Limits('gewicht maximaal 5 kg').rules
assert limits.Limits(long_goal).conflict(background+'gewicht 6 kg '+background)
assert not limits.Limits(long_goal).conflict(background+'gewicht 4 kg '+background)
assert not limits.Limits(long_goal).conflict(background+'eis: 6 kg gewicht '+background)
print('OK | normalized metric and limit parsing uses bounded local context even with maximal irrelevant text')
