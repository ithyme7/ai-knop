"""Check unambiguous Dutch quantity bounds during a single task.

Only a literal user constraint or a matching, explicit answer creates a bound.
A model or page cannot add one. This is a contradiction check, not an oracle
about the page: the caller still needs receipts and a separate final screen.
"""
import re
from decimal import Decimal
from typing import NamedTuple

# Compare in base units using exact decimal fractions.
UNITS={}
def unit(names,dimension,factor,shown):
    for name in names.split():UNITS[name]=(dimension,Decimal(factor),shown)
unit('sec seconde seconden second secondes s','tijd',1,'seconden')
unit('min minuut minuten','tijd',60,'minuten')
unit('uur uren','tijd',3600,'uur')
unit('cm centimeter centimeters','afstand',1,'cm')
unit('m meter meters','afstand',100,'m')
unit('km kilometer kilometers','afstand',100000,'km')
unit('g gram','gewicht',1,'g')
unit('kg kilogram kilo','gewicht',1000,'kg')
unit('ml milliliter','inhoud',1,'ml')
unit('l liter liters','inhoud',1000,'liter')
unit('kb','bestand',1,'kB')
unit('mb','bestand',1000,'MB')
unit('gb','bestand',1000000,'GB')
unit('kib','geheugen',1,'KiB')
unit('mib','geheugen',1024,'MiB')
unit('gib','geheugen',1048576,'GiB')
unit('% procent','percentage',1,'%')
NAMES={
    'tijd':'speling marge buffer speelduur reistijd looptijd wandeltijd duur wachttijd overstaptijd rijtijd vertraging pauzetijd tijdsverschil',
    'afstand':'afstand loopafstand hoogte lengte breedte diepte',
    'gewicht':'gewicht massa draagvermogen laadvermogen',
    'inhoud':'inhoud volume',
    'bestand':'bestandsgrootte opslagruimte opslag',
    'geheugen':'bestandsgrootte opslagruimte opslag',
    'percentage':'lading batterij acculading percentage'
}
for count in ('sterren','plaatsen','zitplaatsen','woorden','pagina’s','punten','personen','stoelen','haltes'):
    unit(count,count,1,count);NAMES[count]=count
WORDS={name:i for i,name in enumerate('nul een twee drie vier vijf zes zeven acht negen tien elf twaalf dertien veertien vijftien zestien zeventien achttien negentien twintig'.split())}
WORDS['één']=1
for tens,name in enumerate('twintig dertig veertig vijftig zestig zeventig tachtig negentig'.split(),2):
    WORDS[name]=tens*10
    for i,stem in enumerate(('een','twee','drie','vier','vijf','zes','zeven','acht','negen'),1):
        for sep in ('en','ën') if i in (2,3) else ('en',):WORDS[stem+sep+name]=tens*10+i
OPS={'minstens':'>=','ten minste':'>=','minimaal':'>=','niet minder dan':'>=',
     'maximaal':'<=','hoogstens':'<=','ten hoogste':'<=','niet meer dan':'<=','hooguit':'<=',
     'minder dan':'<','korter dan':'<','meer dan':'>','langer dan':'>'}
def pattern(values):
    return '(?:'+'|'.join(sorted((re.escape(w) for w in values),key=len,reverse=True))+')'
NUMBER=r'(?:[0-9]{1,6}(?:[.,][0-9]{1,2})?|[a-zéë]{2,24})'
OP=re.compile(r'(?<!\w)('+pattern(OPS)+r')\b')
MEASURE=re.compile(r'(?<![\w.:,\-])('+NUMBER+r')\s*('+pattern(UNITS)+r')(?!\w)')
METRIC=pattern(set(' '.join(NAMES.values()).split()))
BEFORE=re.compile(r'(?<!\w)('+METRIC+r')\s*(?:(?:van|is|bedraagt|wordt|was|=|:)\s*)?$')
AFTER=re.compile(r'^\s*\.?\s*(?:aan )?('+METRIC+r')\b')
# Match ordinary Dutch verbs and adjectives without treating every weight
# near a product name as its mass (a load rating also uses kg).
PREFIX={'gewicht':{'weegt':'gewicht'},'tijd':{'duurt':'duur'}}
SUFFIX={'afstand':{'hoog':'hoogte','breed':'breedte','diep':'diepte','lang':'lengte',
                    'ver':'afstand','lopen':'loopafstand'},
        'gewicht':{'zwaar':'gewicht'},
        'tijd':{'wachten':'wachttijd','lopen':'looptijd','wandelen':'wandeltijd','reizen':'reistijd'}}
LEFT_ALIAS=re.compile(r'\b(\w+)\s*$')
RIGHT_ALIAS=re.compile(r'^\s*(\w+)\b')
CHOSEN=re.compile(r'^\s*(?:(?:de|het|mijn) )?(?:(?:door mij|door mijzelf) )?(?:gekozen|opgegeven|gevraagde|aangegeven) ('+METRIC+r')\b')
TARGET=re.compile(r'(?:'+pattern(OPS)+r'|eis|grens|minimum|maximum)\s*:?\s*$')
NO_MATCH=re.compile(r'\b(?:geen (?:enkele |van (?:de |deze )?)?(?:opties?|resulta(?:at|ten)|kandidaten?|voorstellingen?|ritten?) (?:voldoet|voldoen|past|passen|is|zijn)|geen passende|niets voldoet|niet haalbaar|niet mogelijk)\b')
SYMBOL=re.compile(r'(?<![=<>≤≥!/\-])(?:<=|>=|≤|≥|<|>)(?=\s*\d)')
SPELL={'<=':'maximaal','≤':'maximaal','>=':'minimaal','≥':'minimaal','<':'minder dan','>':'meer dan'}
SHORT=re.compile(r'\b(min|max)\.?(?=\s*\d)')
PAIR=re.compile(r'(?<![\w.:,\-])('+NUMBER+r')(?:\s*('+pattern(UNITS)+r'))? of ('+NUMBER+r')\s*('+pattern(UNITS)+r')(?!\w)')
def norm(s):
    s=s.casefold().replace("'",'’')
    if any(sign in s for sign in '<>≤≥'):s=SYMBOL.sub(lambda m:' '+SPELL[m[0]]+' ',s)
    if 'min' in s or 'max' in s:
        def expand(m):
            end=m.start()
            while end and m.string[end-1].isspace():end-=1
            start=end
            while start and (m.string[start-1].isalnum() or m.string[start-1]=='_'):start-=1
            preceding=m.string[start:end]
            if preceding and (preceding in WORDS or preceding.isdigit()):return m[0]
            return m[1]+'imaal '
        s=SHORT.sub(expand,s)
    return ' '.join(s.split())
def number(s):
    if s in WORDS:return Decimal(WORDS[s])
    if re.fullmatch(r'[0-9]{1,6}(?:[.,][0-9]{1,2})?',s):return Decimal(s.replace(',','.'))
def quantity(m):
    if not m:return
    num=number(m[1])
    if num is None:return
    dimension,factor,unit=UNITS[m[2]]
    # "19.24 uur" might be a clock time. Do not interpret it as a duration.
    if unit=='uur' and '.' in m[1]:return
    return dimension,num*factor,str(num).replace('.',',')+' '+unit
def answer_pair(q,name):
    # Resolve an explicit ordinal only for exactly two quantities with one
    # shared unit and metric. Other numbers or options make it ambiguous.
    if q.count(' of ')!=1:return
    m=PAIR.search(q)
    if not m or number(m[1]) is None or number(m[3]) is None:return
    if m[2] and UNITS[m[2]]!=UNITS[m[4]]:return
    if not matches(name,UNITS[m[4]][0]):return
    rest=q[:m.start()]+' '+q[m.end():]
    if any(x!=name for x in re.findall(r'\b'+METRIC+r'\b',rest)):return
    if re.search(r'\d',rest) or any(x!='een' and x in WORDS for x in rest.split()):return
    return m[1]+' '+m[4],m[3]+' '+m[4]
def matches(name,dimension):return name in NAMES[dimension].split()
def metric(prev,tail,dimension):
    if dimension==NAMES[dimension]:return dimension
    right=AFTER.search(tail);left=BEFORE.search(prev)
    lhs=left[1] if left else None
    rhs=right[1] if right else None
    if not lhs and dimension in PREFIX:
        word=LEFT_ALIAS.search(prev)
        if word:lhs=PREFIX[dimension].get(word[1])
    if not rhs and dimension in SUFFIX:
        word=RIGHT_ALIAS.match(tail)
        if word:rhs=SUFFIX[dimension].get(word[1])
    if lhs and rhs and lhs!=rhs:return
    name=rhs or lhs
    if name and matches(name,dimension):return name
def compare(value,sign,threshold):
    if sign=='>=':return value>=threshold
    if sign=='<=':return value<=threshold
    if sign=='<':return value<threshold
    if sign=='>':return value>threshold
    return False

class Limit(NamedTuple):
    name:str
    dimension:str
    sign:str
    threshold:Decimal
    shown:str
    def hint(self):
        return self.name+' '+self.sign+' '+self.shown
    def conflict(self,text):
        last=None
        for m in MEASURE.finditer(text):
            v=quantity(m)
            if not v or v[0]!=self.dimension:continue
            # Limits.conflict normalizes whitespace first. All metric and
            # target patterns are limited to a few adjacent words. Keep a
            # larger margin than any matching phrase plus its boundary.
            prefix=text[max(0,m.start()-128):m.start()]
            if TARGET.search(prefix):continue
            label=metric(prefix,text[m.end():m.end()+128],self.dimension)
            if label==self.name:
                if compare(v[1],self.sign,self.threshold):return ''
                last=v
        if last is None:return ''
        return 'Voor '+self.name+' meldde je '+last[2]+'. De eis is '+self.hint()+'.'


class Limits:
    def __init__(self,goal):
        self.rules=[]
        self.unresolved={}
        g=norm(goal)
        if not OP.search(g):return
        for op in OP.finditer(g):
            if len(self.rules)+len(self.unresolved)>=6:break
            # norm() collapses whitespace; these anchored phrases use at
            # most two words. Keep the left context ample for the boundary,
            # without copying/scanning the entire goal for skipped limits.
            near=g[max(0,op.start()-48):op.start()]
            if re.search(r'\b(?:liever|bij voorkeur|ongeveer|geen|misschien|voorbeeld|niet)\s*$',near):continue
            start=g[max(0,op.start()-128):op.start()]
            after=g[op.end():op.end()+256].lstrip()
            sign=OPS[op[1]]
            requested=CHOSEN.match(after)
            if requested:
                self.unresolved[requested[1]]=sign
                continue
            m=MEASURE.match(after)
            v=quantity(m)
            if not v:continue
            label=metric(start,after[m.end():],v[0])
            if not label:continue
            self.rules.append(Limit(label,v[0],sign,v[1],v[2]))
    def clarify(self,question,answer):
        if not self.unresolved:return
        q=norm(question);a=norm(answer).strip(' .!')
        a=re.sub(r'^(?:doe maar|graag|ik kies(?: voor)?|ik wil) ','',a)
        a=re.sub(r',? (?:graag|aub|alsjeblieft)$','',a)
        for name,sign in list(self.unresolved.items()):
            if not re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)',q):continue
            value=a
            if a in ('de eerste','de tweede','1','2'):
                pair=answer_pair(q,name)
                if a.startswith('de '):
                    if not pair:continue
                    value=pair[int(a=='de tweede')]
                elif pair:continue  # a quantity and an option number can differ
            m=MEASURE.match(value)
            if m and value[m.end():].strip() not in ('',name):continue
            # A bare number is sufficient only if the question supplied a
            # single, unambiguous unit for this exact user-specified measure.
            if not m and number(a) is not None:
                units={}
                for z in MEASURE.finditer(q):
                    if quantity(z):
                        dimension,factor,_=UNITS[z[2]]
                        units[(dimension,factor)]=z[2]
                if len(units)==1:m=MEASURE.fullmatch(a+' '+next(iter(units.values())))
            v=quantity(m)
            if not v or not matches(name,v[0]):continue
            self.rules.append(Limit(name,v[0],sign,v[1],v[2]))
            del self.unresolved[name]
    def conflict(self,text):
        if not self.rules:return ''
        text=norm(text)
        if NO_MATCH.search(text):return ''
        return ' '.join(error for rule in self.rules if (error:=rule.conflict(text)))
    def hints(self):
        return [r.hint() for r in self.rules]

