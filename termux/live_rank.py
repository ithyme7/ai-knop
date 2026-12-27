"""Recompute bounded comparisons from candidate values the model read.
A check may veto a result, never grant permission or select an Android action.
The table is ephemeral. OCR and transcription still require visual evidence.
"""
import re
from live_limits import (Limits, METRIC, OP, MEASURE, NO_MATCH, compare, matches,
                         norm, number, quantity, metric)

# Enable only for a complete ordered comparison explicitly stated by the
# user. Unknown preferences, free choices and conditional rules stay with
# the general planner. Each column has a user-supplied metric and unit.
COUNT=re.compile(r"\bvergelijk (?:de |alle )?([0-9]{1,2}|[a-zë]{3,8})\b")
ORDER=re.compile(r"\b(hoogste|grootste|meeste|langste|kleinste|laagste|minste|kortste) ("+METRIC+r")\b")
TIE=re.compile(r"\bbij (?:een )?gelijk(?:e)? (?:stand|score|uitkomst|"+METRIC+r")\b")
SHORT=re.compile(r"\b(lichtste|zwaarste|snelste|vroegste|goedkoopste|duurste|beste|mooiste|dichtstbijzijnde)\b")
UNKNOWN=re.compile(r"\b(?:tenzij|liever|ongeveer|niet alleen|als|of|indien|anders|voorkeur|behalve|uitsluitend als|hooguit rond|gemiddeld|gemiddelde|combinatie|verhouding|gewogen|daarna nog|in plaats van|zo nodig)\b")
NAME=re.compile(r"[^\W_][\w .’'\-]{0,47}")
LOW={'kleinste','laagste','minste','kortste'}
BAD_ROWS='Neem alle kandidaten één keer op, met de naam en elke gevraagde waarde inclusief eenheid. Lees ontbrekende waarden opnieuw.'
BAD_RANK='Controleer eerst alle harde eisen. Sorteer daarna de overblijvers op de hoofdmaat en pas bij gelijke stand de tweede maat toe.'
BAD_VALUE='De waarden in je uitkomst komen niet overeen met de gegevens van de winnende rij. Lees de bron opnieuw.'
FIELD='meetrijen'
SCHEMA={'type':'array','items':{'type':'string'}}
class Ranking:
    def __init__(self,count,columns,rules,order,required):
        self.count=count
        self.columns=tuple(columns)
        self.rules=tuple(rules)
        self.order=tuple(order)
        self.required=tuple(required)
    @classmethod
    def parse(cls,goal):
        if not isinstance(goal,str) or len(goal)>3600:return
        g=norm(goal)
        if 'vergelijk ' not in g or 'naam' not in g or UNKNOWN.search(g):return
        count=COUNT.findall(g)
        n=number(count[0]) if len(count)==1 else None
        if n is None or not 2<=n<=12:return
        count_end=COUNT.search(g).end()
        rest=g[count_end:]
        # "vergelijk vier prijzen" and "vergelijk vier jaar" differ.
        if re.match(r"\s+(?:dagen|jaar|jaren|keer|maanden|weken|uur|minuten|meter|euro|miljoen|duizend|van)\b",rest):return
        limits=Limits(g)
        if not limits.rules or limits.unresolved or len(OP.findall(g))!=len(limits.rules):return
        titles=list(ORDER.finditer(g))
        ties=list(TIE.finditer(g))
        short=list(SHORT.finditer(g))
        if not titles or len(titles)+len(short)!=1+len(ties) or len(ties)>1:return
        first=titles[0]
        if first.start()<count_end or not re.search(r"\b(?:kies|zoek|vind|bepaal|selecteer|neem)\b",g[count_end:first.start()]):return
        # A negated or conditional selection is outside this checker.
        start=g[count_end:first.end()]
        if re.search(r"\b(?:geen|niet|nooit|zonder|vermijd|negeer|uitgezonderd)\b",start):return
        order=[(first[2],first[1] in LOW)]
        if ties:
            tie=ties[0]
            second=(titles[1:] or short)[0]
            if not first.end()<=tie.start()<tie.end()<=second.start():return
            if re.search(r"\b(?:geen|niet|nooit|zonder)\b",g[first.end():second.end()]):return
            on=tie[0].split()[-1]
            if on not in (first[2],'stand','score','uitkomst'):return
            if short:
                if second[1] not in ('lichtste','zwaarste'):return
                masses={x.name for x in limits.rules if x.name in ('gewicht','massa')}
                if len(masses)!=1:return
                order.append((next(iter(masses)),second[1]=='lichtste'))
            else:order.append((second[2],second[1] in LOW))
            if order[0][0]==order[1][0]:return
        columns=list(dict.fromkeys([r.name for r in limits.rules]+[k for k,_ in order]))
        if len(columns)>5:return
        # Only require the measured values the user requested in the
        # output. A name-only request must remain name-only.
        output=g[g.rfind('naam'):]
        required=[k for k in columns if re.search(r'\b'+re.escape(k)+r'\b',output)]
        return cls(int(n),columns,limits.rules,order,required)
    def hint(self):
        return dict(aantal=self.count,volgorde='naam|'+'|'.join(self.columns),
                    rangorde=[k+(' oplopend' if low else ' aflopend') for k,low in self.order])
    def table(self,strings):
        if not isinstance(strings,list) or len(strings)!=self.count:return
        rows={}
        for line in strings:
            if type(line) is not str or len(line)>200:return
            cells=[s.strip() for s in line.split('|')]
            if len(cells)!=len(self.columns)+1 or not NAME.fullmatch(cells[0]):return
            key=norm(cells[0])
            if not key or key in rows:return
            data={}
            for name,cell in zip(self.columns,cells[1:]):
                v=quantity(MEASURE.fullmatch(norm(cell)))
                if not v or not matches(name,v[0]) or len(cell)>32:return
                data[name]=v[:2]
            rows[key]=data
        for column in self.columns:
            if len({r[column][0] for r in rows.values()})!=1:return
        if any(cell[r.name][0]!=r.dimension for r in self.rules for cell in rows.values()):return
        return rows
    def winners(self,rows):
        def eligible(row):
            return all(compare(row[r.name][1],r.sign,r.threshold) for r in self.rules)
        def score(row):
            return tuple(row[k][1] if low else -row[k][1] for k,low in self.order)
        ranked={k:score(row) for k,row in rows.items() if eligible(row)}
        if not ranked:return set()
        best=min(ranked.values())
        return {key for key,score in ranked.items() if score==best}
    def issue(self,strings,text,writing):
        rows=self.table(strings)
        if rows is None:return BAD_ROWS
        if not isinstance(text,str) or not text or len(text)>4000:return BAD_RANK
        out=norm(text)
        winners=self.winners(rows)
        if not winners:
            if not writing and NO_MATCH.search(out):return ''
            return 'Volgens deze gegevens valt elke optie buiten de grenzen. Controleer de metingen en schrijf geen ongefundeerde winnaar.'
        labels={key for key in rows if re.search(r'(?<!\w)'+re.escape(key)+r'(?!\w)',out)}
        # Do not silently substitute a different name in prose or in a note.
        if len(labels)!=1 or not labels<=winners or NO_MATCH.search(out):return BAD_RANK
        row=rows[next(iter(labels))]
        # Confirm both value and unit in the requested output. A decimal
        # amount in kg can match grams, but mass and capacity must not swap.
        vals=[]
        clean=re.sub(r'(?<=\d)[ .](?=\d{3}(?:\s|[a-z]))','',out)
        for m in MEASURE.finditer(clean):
            v=quantity(m)
            if not v:continue
            prev=clean[:m.start()]
            name=metric(prev,clean[m.end():],v[0])
            if not name and v[0]=='gewicht' and re.search(r'\bdraagt\s*$',prev):name='draagvermogen'
            if name in row and row[name]!=v[:2]:return BAD_VALUE
            vals.append((name,v[:2]))
        for col in self.required:
            match=next((x for x in vals if x==(col,row[col])),None)
            if not match:match=next((x for x in vals if x==(None,row[col])),None)
            if not match:return BAD_VALUE
            vals.remove(match)
        return ''

INSTRUCTION="""Bij rekencontrole alleen voor done of het schrijven of voorbereiden van de uitkomst:
geef in meetrijen één tekst per vergeleken kandidaat, ook de afvallers. Vul elke rij in de opgegeven
kolomvolgorde met | ertussen. Gebruik de exacte naam en per maat een getal met eenheid. Geen koprij.
Gebruik alleen gegevens die je in de bronnen las. Vul bij elke andere stap meetrijen met [].
Toets eerst alle grenzen. Gebruik de tweede sortering pas bij gelijke stand. Noem in de uitkomst
de winnaar met de gevraagde waarden. Voeg de meetrijen zelf nooit toe aan een notitie of antwoord."""



# Optional local arithmetic on numbers transcribed by the model. The only
# outputs are integers in an answer template. It can neither pick an action
# nor supply proof, and does not vouch for the model's reading of a screen.
GRID='rekentabel'
GRID_SCHEMA=dict(type='array',items=dict(type='object',additionalProperties=False,
    required=['rijen','sleutel','filters','volgorde'],properties=dict(
        rijen=dict(type='array',items=dict(type='string')),
        sleutel=dict(type='integer'),
        filters=dict(type='array',items=dict(type='string')),
        volgorde=dict(type='array',items=dict(type='integer')))))
GRID_GUIDE="""
Moet je uit een tabel met gehele getallen meerdere rijen tellen, optellen of rangschikken?
Gebruik dan bij done één rekentabel en vul de uitkomst in answer met de onderstaande velden.
In andere gevallen is rekentabel []. Het verandert niets aan de bewijsregels.
Neem in rijen ALLE gelezen rijen op, ook die buiten de grens, vanaf het eerste beeld.
Per rij één tekenreeks met de relevante gehele getallen gescheiden door spaties, in vaste
kolomvolgorde, maximaal 6 kolommen, 96 rijen. Controleer alle cijfers tegen het beeld.
Kolomnummers beginnen bij 1. sleutel is het nummer van een unieke ID-kolom om overlap
te verwijderen, of 0 zonder ID. filters bevat eisen zoals "2>=15" en "3<40". Gebruik
de echte kolomnummers en grenzen. volgorde bevat sorteerkolommen, positief oplopend,
negatief aflopend. Lege lijst als niet van toepassing. Zet in answer voor het aantal na
filters [[n]], voor de som van kolom K [[som:K]], voor de waarde van kolom K op positie
R na sortering [[R:K]]. Vul R en K in met getallen vanaf 1. Geen uitgerekende waarden
naast deze velden. De telefoon vult ze in. Verzin geen ontbrekende waarden of beslisregels.
"""
_CELL=re.compile(r'-?(?:0|[1-9][0-9]{0,8})')
_RULE=re.compile(r'([1-6])\s*(<=|>=|=|<|>)\s*(-?(?:0|[1-9][0-9]{0,8}))')
_SLOT=re.compile(r'\[\[(n|(?:som|[1-9][0-9]?):[1-6])\]\]')
def calculate(grids,template,stats=None):
    """No expression evaluation, model-provided code, file access or retained rows."""
    import operator
    def need(condition):
        if not condition:raise ValueError('rekentabel')
    def many(values,limit):
        return type(values) is list and len(values)<=limit
    need(many(grids,1) and grids and type(template) is str and 0<len(template)<=650)
    grid=grids[0]
    need(type(grid) is dict and set(grid)==set(GRID_SCHEMA['items']['required']))
    key,order,filters,entries=(grid[k] for k in ('sleutel','volgorde','filters','rijen'))
    need(many(entries,96) and entries and many(filters,12) and many(order,6))
    rows=[];index={}
    for text in entries:
        need(type(text) is str and len(text)<=72)
        values=text.split(' ')
        need(1<=len(values)<=6 and all(_CELL.fullmatch(v) for v in values))
        row=tuple(map(int,values))
        if not rows:
            width=len(row)
            need(type(key) is int and 0<=key<=width)
        need(len(row)==width)
        if key:
            token=row[key-1]
            if token in index:
                need(index[token]==row)
                continue
            index[token]=row
        rows.append(row)
    distinct=len(rows)
    ops={'<':operator.lt,'>':operator.gt,'=':operator.eq,'<=':operator.le,'>=':operator.ge}
    for rule in filters:
        need(type(rule) is str and len(rule)<=24)
        match=_RULE.fullmatch(rule)
        need(match and int(match[1])<=width)
        column=int(match[1])-1
        test,limit=ops[match[2]],int(match[3])
        rows=[r for r in rows if test(r[column],limit)]
    need(all(type(o) is int and 0<abs(o)<=width for o in order))
    need(len({abs(o) for o in order})==len(order))
    def sort_key(r):
        return tuple(r[abs(o)-1]*(1 if o>0 else -1) for o in order)
    if order:rows.sort(key=sort_key)
    def replace(m):
        what=m[1]
        if what=='n':return str(len(rows))
        rank,col=what.split(':')
        c=int(col)-1
        need(c<width)
        if rank=='som':return str(sum(row[c] for row in rows))
        need(int(rank)<=len(rows))
        record=rows[int(rank)-1]
        if order:
            # Tied rows with different requested values require an explicit tie breaker.
            need(all(r[c]==record[c] for r in rows if sort_key(r)==sort_key(record)))
        return str(record[c])
    answer,count=_SLOT.subn(replace,template)
    need(1<=count<=32 and '[[' not in answer and ']]' not in answer and len(answer)<=650)
    if stats is not None:
        # A trace can distinguish omitted rows from an unused result, but
        # never reconstruct a source cell, cutoff or answer from this list.
        kinds=[m[1] for m in _SLOT.finditer(template)]
        stats[:]=[len(entries),distinct,width,len(filters),len(rows),kinds.count('n'),
                  sum(k.startswith('som:') for k in kinds),sum(k[0].isdecimal() for k in kinds),
                  int(any(c.isdecimal() for c in _SLOT.sub('',template)))]
    return answer
