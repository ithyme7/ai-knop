"""Default numeric history. Explicit local replays live separately in private_debug.

The only accepted data are small, checked integers. Names are decoded for display
from local codebooks. The task itself does not depend on this optional module.
"""
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import time

KEEP = 12
HOURS = 24
FIRST = 6
TAIL = 144
CAP = FIRST + TAIL
# The opt-in profile adds an event to every decision. A real, busy
# WebView can also produce several rechecks per step. Bound both modes.
TEST_CAP = 2048
LIMIT = 262144
MAX = 2147483647
STEP_LIMIT = 800008
PHASE = ('overig','app en laden','scherm lezen','vensterbeeld','beslissen',
         'akkoord','schermtoestemming','pauze','herstel','aanwijzer','meekijken','keuze')
GATE = ('','wacht op akkoord','wacht op schermtoestemming','gepauzeerd','wacht op keuze','actief')
REPORT = ('','klaar','gestopt','pauze','overname','keten-gelukt','proef-gelukt',
          'omweg-gelukt','kleurproef-gelukt','proef-gestopt','verlopen','venster',
          'controle','onvolledig','keuze','veiligheid','toegang','vastgelopen',
          'limiet','verbinding','afgebroken','onderbroken')
STATUS = ('bezig','afgerond','gestopt','gepauzeerd','overname','keten gelukt','proef gelukt',
          'omweg gelukt','kleurproef gelukt','proef gestopt','tijd verstreken','venster weg',
          'controle gestopt','onvolledig','keuze nodig','veiligheidsstop','toegang nodig',
          'vastgelopen','limiet bereikt','verbinding weg','geen eindbericht','verbinding gesloten')
ACTION = ('','choose','wait','inspect','ask','point','watch','done')
DECISIONS = ('onbekend','kies','wacht','beeld nodig','vraag','wijs aan','kijk mee','eindcontrole')
OPTION = ('','nav','named','scroll','back','app','input','search','review','compose','write','mark','indicator')
KINDS = ('','navigatie','genoemde knop','scroll','terug','andere app','zoekveld','zoeken','inhoud','opstellen','tekst invoegen','markeren','status')
REASONS = ('','laden','herstel','controle','verbinding','route','keuze','veiligheid','toegang','beeld')
CAUSE = ('','overname door gebruiker afgewend','andere route nodig','eindantwoord te vroeg',
         'ongeldige knopkeuze','modelaanvraag onderbroken','bewijs voor deeldoel ontbrak','herhaald laden',
         'uitkomst voldeed niet aan je grens','wacht op dezelfde Codex-aanvraag',
         'modelstap onjuist gevormd','model koos geen bestaande knop','zoekterm buiten opdracht',
         'geen geldige inhoudsrij','antwoordtekst leeg, ongeldig of te lang','tijdslimiet voor modelantwoord bereikt',
         'antwoordtekst ontbreekt','ongeldige tekens in antwoord','antwoordtekst te lang')
SCAN = ('','surface','scope','direction','plan','single','requested','local','combined','motion','changed','page','revisit',
        'lists','loading','vertical','apps','limited','grid','hint','digits')
SCAN_LABEL = ('','geen bevestigde leesroute voor dit scherm','taak of bediening vraagt een losse stap',
              'geen unieke optie omlaag','andere deelstap nog nodig of onbevestigd',
              'model koos één stap','leesgroep aangevraagd','lokaal doorgelezen',
              'schermdelen samen aangeboden','leesgroep onderbroken door onzekere beweging',
              'leesgroep onderbroken na verandering','volledige pagina','gemiste delen opnieuw bekijken',
              'meerdere lijsten of onduidelijke scrolrichting','pagina laadt nog',
              'geen verticale lijst gevonden','leesgroep vraagt één gekozen app',
              'de opdracht of keuze vraagt losse stappen','lokaal gerekend met gelezen rijen',
              'cijfers aangeboden, model koos eigen rijen','model koos lokaal herkende cijfers')
assert len(SCAN)==len(SCAN_LABEL)
MISSING = ('bronapp','eindapp','knop','tekstinvoer','detailpagina','zoekresultaat','eerste stap','eindmarkering','deeldoel','geladen pagina','gekozen grens')
SIGNALS = (
    "onbekend",  # 0 NONE
    "taak gestart",  # 1 BEGIN
    "oefening gestart",  # 2 LAB
    "meekijken gestart",  # 3 WATCHING
    "snelle opdracht gestart",  # 4 DIRECT
    "app gestart of geactiveerd",  # 5 OPEN
    "zoekactie gestart",  # 6 SEARCH
    "zoekveld ingevuld",  # 7 FIELD
    "zoektoets geaccepteerd",  # 8 IME
    "tik geaccepteerd",  # 9 TOUCH
    "scroll geaccepteerd",  # 10 SCROLL
    "terug geaccepteerd",  # 11 BACK
    "tekst aangeboden",  # 12 TYPE
    "actie geweigerd of niet beschikbaar",  # 13 REJECT
    "scherm gewijzigd vóór uitvoering",  # 14 STALE
    "herhaling geblokkeerd",  # 15 REPEAT
    "onvolledig scherm",  # 16 PARTIAL
    "geen bruikbare knoppen",  # 17 EMPTY
    "geen zichtbare verandering",  # 18 NO_EFFECT
    "wachten op stabiel scherm",  # 19 SETTLE
    "antwoord te laat",  # 20 LATE
    "gepauzeerd",  # 21 HOLD
    "hervat",  # 22 RESUME
    "wacht op keuze",  # 23 QUESTION
    "keuze ontvangen",  # 24 ANSWER
    "wacht op akkoord",  # 25 REVIEW
    "akkoord ontvangen",  # 26 ACCEPT
    "wacht op schermtoestemming",  # 27 SHARE
    "vensterbeeld beschikbaar",  # 28 VISION
    "beeld nog niet klaar",  # 29 IMAGE_BUSY
    "controle geweigerd",  # 30 GUARD
    "gekozen venster ontbreekt",  # 31 WINDOW
    "tijdslimiet bereikt",  # 32 DEADLINE
    "ingevoerde tekst exact teruggelezen",  # 33 EXACT
    "zoekterm op pagina gezien",  # 34 RESULT
    "gevraagde markering zichtbaar",  # 35 LABEL
    "app op voorgrond bevestigd",  # 36 ACTIVE
    "oefendoel op telefoon bevestigd",  # 37 LAB_OK
    "eindantwoord volgens model",  # 38 INFER
    "eindcontrole door telefoon",  # 39 PROVEN
    "doel niet bevestigd",  # 40 UNFINISHED
    "STOP bedekt het doel",  # 41 PROTECTED
    "beslissing niet beschikbaar",  # 42 ERROR
    "scherm voor beslissing gereed",  # 43 READ
    "deel van telefoonmeting ontbreekt",  # 44 DROPPED
    "nieuwe schermcontrole gelukt",  # 45 RELOAD
    "wachtlimiet bereikt",  # 46 WAIT_END
    "wacht op zoektoets",  # 47 IME_DELAY
    "scherm verschilt van vorige meting",  # 48 CHANGED
    "scherm gelijk aan vorige meting",  # 49 SAME
    "vensterbeeld geweigerd",  # 50 RETRY_IMAGE
    "bediening niet beschikbaar",  # 51 DISABLED
    "eindcontrole gestart",  # 52 ARRIVED
    "zoekveld lokaal gekozen",  # 53 LOCAL_SEARCH
    "zoekknop lokaal gekozen",  # 54 LOCAL_TAP
    "tekst niet teruggelezen",  # 55 WRITE_FAIL
    "zoektoets niet geaccepteerd",  # 56 REFUSED_IME
    "zoekresultaat nog niet zichtbaar",  # 57 UNCONFIRMED
    "scherm opnieuw getekend",  # 58 REDRAW
    "lege laadpagina, lokaal wachten",  # 59 LOADING
    "laadpagina verdwenen",  # 60 LOADED
    "schermcontrole vervroegd",  # 61 AWAKE
    "laadpagina blijft staan",  # 62 BUSY
    "lijstpositie vooruitgegaan",  # 63 ADVANCED
    "wacht op tekst in hetzelfde veld",  # 64 WRITE_DELAY
    "wacht op zoekterm in hetzelfde veld",  # 65 FIELD_DELAY
    "resultaat onder taakakkoord",  # 66 TASK_ROW
    "keuze tussen gelijke doelen",  # 67 REVIEW_DUPLICATE
    "pictogram zonder naam",  # 68 REVIEW_ICON
    "effect van knop niet eenduidig",  # 69 REVIEW_ACTION
    "buiten het taakakkoord",  # 70 REVIEW_SCOPE
    "ontbrekend schermonderdeel",  # 71 PART_NULL
    "te veel schermonderdelen",  # 72 PART_SIZE
    "leestijd overschreden",  # 73 PART_TIME
    "ongeldige schermstatus",  # 74 PART_CHANGED
    "leesfout van Android",  # 75 PART_API
    "volledige pagina hersteld",  # 76 PART_OK
    "lokaal vervolg gecontroleerd",  # 77 REFLEX
    "bekende route gecontroleerd",  # 78 LEARNED
    "voorspelling verworpen",  # 79 DISCARD
    "andere route beoordeeld",  # 80 FALLBACK
    "positie opnieuw meten",  # 81 REPOSITION
    "stabiele positie gecontroleerd",  # 82 REPOSITION_OK
    "pagina achter menu laadt",  # 83 PAGE_BUSY
    "lokaal doorzoeken",  # 84 FIND_LOCAL
    "titel direct in beeld gevraagd",  # 85 FIND_SHOW
    "doel in beeld gecontroleerd",  # 86 FIND_CONFIRMED
    "richting van de verplaatsing onbevestigd",  # 87 MOTION_UNKNOWN
    "scherm vernieuwd tijdens observatie",  # 88 REOBSERVE
    "afgeschermd bij privacycontrole",  # 89 PRIVATE_VIEW
    "venster niet beschikbaar bij controle",  # 90 LOST_VIEW
    "voorstel niet geldig voor de huidige opties",  # 91 INVALID_STEP
    "stap buiten leesopdracht",  # 92 READ_ONLY
    "Android markeert een veld of element als gevoelig",  # 93 VIEW_SECRET
    "onderdeel uit ander venster",  # 94 VIEW_FOREIGN
    "invoerveld niet af te schermen",  # 95 VIEW_MASK
    "afgeschermd op beschrijving of hint",  # 96 VIEW_HINT
    "afgeschermd op zichtbare tekst",  # 97 VIEW_TEXT
    "opnieuw controleren zonder beeld of actie",  # 98 VIEW_RECHECK
    "twee nieuwe controles geslaagd",  # 99 VIEW_SAFE
)
# Row [elapsed_ms, app, event, ...]. DEC adds values
# [turn, via, decision, option, reason, ms, progress, required, missing, changed, count, visual, cause, optional scan].
DEC = 100
ERROR = DEC+1
PENDING = DEC+2
# Additional integers require explicit test mode. Never
# serialize prompts, screen strings, package names, responses or images.
TEST=DEC+3
TIMING=DEC+4
ARITHMETIC=DEC+5
MENU=DEC+6
CHECKS_MENU=('','stap bevestigd','andere controle nodig','ander venster of geen gewoon menu',
             'geplande knop ontbreekt of dubbel','herkenningspunt ontbreekt of dubbel','zichtbare tekst opnieuw beoordelen',
             'vooraf gekozen omweg bevestigd')
MENU_LIMITS=(1,1,2,6,1,1,len(CHECKS_MENU)-1)
GRID_LIMITS=(96,96,6,12,96,32,32,32,1)
ERROR_NAMES=('onbekend','scherm of volgorde ongeldig','modelprotocol afgewezen',
             'ongeldig voorstel na herstel','model of looptijd','verbinding met Android',
             'verwerking mislukt')
INTENTS=('openen','zoeken','scrollen','lezen','vergelijken','schrijven','bedienen')
AIMS=(r'open|bekijk|ga naar',r'zoek|zoeken|vind',r'scroll|scrol|veeg|swipe',r'lees|vertel|vat samen|beschrijf',
      r'vergelijk|goedkoopste|snelste|bereken',r'schrijf|typ|vul|maak een notitie',r'tik|klik|kies|druk')
AIM_PATTERNS=tuple(re.compile(r'\b(?:'+w+r')\b',re.I) for w in AIMS)
T_ROLES=('','knop','beeldknop','rij met tekst','inhoudsrij','leeg veld','veld met focus')
# tick, goal categories, tree shape, offered actions and chosen element
TEST_LIMITS=(MAX,2,TEST,STEP_LIMIT,127,8192,8192,8192,8192,8192,8192,1,32,32,32,32,32,6)
# Optional same-task comparison. Only counts and enums survive a turn.
SCENE_LIMITS=(3,45,45,45,32,1)
# Readable rows, actions in four regions, chosen region, retained excerpts, return.
READ_LIMITS=(18,32,32,32,32,4,8,1)
SCENE_END=len(TEST_LIMITS)+len(SCENE_LIMITS)
REGION_NAMES=('','pagina','lijst','werkbalk','buiten pagina')
VIEW=('','eerste beeld','zelfde beeld','beeld gewijzigd')
def test_detail(row):
    tick,mask,nodes,shown,buttons,lists,edit,ambig,web,offered,fields,scroll,contents,index,role=row[3:len(TEST_LIMITS)]
    goal=' + '.join(word for i,word in enumerate(INTENTS) if mask&(1<<i)) or 'overig'
    text='%d %s · %s · %d/%d zichtbaar · %d klikbaar · %d lijsten · %d velden'%(
        tick,goal,'WebView' if web else 'Android',shown,nodes,buttons,lists,edit)
    if ambig:text+=' · %d dubbele labels'%ambig
    text+=' · %d opties (%d invulbaar, %d scroll, %d inhoud)'%(offered,fields,scroll,contents)
    if index:text+=' · voorstel #%d%s'%(index,' '+T_ROLES[role] if role else '')
    if len(row)>len(TEST_LIMITS):
        picture,labels,added,lost,moved,revisit=row[len(TEST_LIMITS):SCENE_END]
        if picture:text+=' · '+VIEW[picture]
        text+=' · %d tekstlabels (+%d, −%d)'%(labels,added,lost)
        if moved:text+=' · %d verschoven'%moved
        if revisit:text+=' · beeld, labels en posities gelijk'
    if len(row)>SCENE_END:
        lines,page,items,bar,outside,area,prior,resumed=row[SCENE_END:]
        text+=' · %d leesregels · %d eerdere schermen'%(lines,prior)
        for group,count in zip(REGION_NAMES[1:],(page,items,bar,outside)):
            if count:text+=' · %s %d'%(group,count)
        if area:text+=' · keuze in gebied ‘%s’'%REGION_NAMES[area]
        if resumed:text+=' · hervat na afscherming'
    return text

IMAGE_START=('','gestart met alleen knoppen','knop ‘Start zonder beeld’ gebruikt',
             'gestart met vensterbeeld','vensterbeeld en zoekplan van Codex','beeld later op te vragen')
def image_start(op):
    if op.get('vision') is True:return 4 if 'browserPlan' in op else 3
    if op.get('withoutImageButton') is True:return 2
    return 5 if op.get('canInspect') is True else 1

ROW_LIMITS = (MAX,2,PENDING,STEP_LIMIT,1,len(ACTION)-1,len(OPTION)-1,
              len(REASONS)-1,MAX,96,96,(1<<len(MISSING))-1,3,200,1,len(CAUSE)-1,len(SCAN)-1,len(IMAGE_START)-1)
COUNTS = ('version','start','client','status','steps','tick','gate','kind','events','model',
          'local','retries','wait','late','changes','no_effect','reject','decision_ms','max_ms',
          'slowest','source','gaps','known','ms','touched')
BOUNDS = (1,10**14,999,len(REPORT)-1,100000,STEP_LIMIT,5,4,MAX,STEP_LIMIT,
          STEP_LIMIT,STEP_LIMIT,STEP_LIMIT,MAX,MAX,MAX,MAX,MAX,MAX,STEP_LIMIT,4,MAX,1,MAX,10**14)
assert len(COUNTS)==len(BOUNDS)
FILENAME = re.compile(r'[0-9]{13,14}-[0-9]{1,6}\.json\Z')

def valid(n, hi=MAX):
    return type(n) is int and 0<=n<=hi

def num(n, hi=MAX):
    return n if valid(n,hi) else 0

def code(val, names):
    return names.index(val) if type(val) is str and val in names else 0

def vector(seq, count):
    return type(seq) is list and len(seq)==count and all(valid(i) for i in seq)

def row_ok(r):
    if type(r) is list and len(r) in (len(TEST_LIMITS),SCENE_END,SCENE_END+len(READ_LIMITS)) and r[2]==TEST:
        if not all(valid(n,h) for n,h in zip(r,TEST_LIMITS)):return False
        if len(r)>SCENE_END:
            counts=r[SCENE_END:]
            if not all(valid(n,h) for n,h in zip(counts,READ_LIMITS)):return False
            area=counts[5]
            if sum(counts[1:5])>r[12] or area and (not r[16] or not counts[area]):return False
        if len(r)>len(TEST_LIMITS):
            picture,labels,added,lost,moved,revisit=r[len(TEST_LIMITS):SCENE_END]
            if not all(valid(n,h) for n,h in zip(r[len(TEST_LIMITS):],SCENE_LIMITS)):return False
            if (not picture or added>labels or moved>r[12] or (picture==1 and (added or lost or moved)) or
                    revisit and (picture!=2 or added or lost or moved)):return False
        return r[16]<=r[12] and r[7]<=r[6]<=r[5]
    if type(r) is list and len(r)==4+len(MENU_LIMITS) and r[2]==MENU:
        return (vector(r,len(r)) and r[1]<=2 and 0<r[3]<=STEP_LIMIT and
                all(x<=limit for x,limit in zip(r[4:],MENU_LIMITS)) and r[5]<=r[4]
                and (r[7]>0 or not (r[8] or r[9])))
    if type(r) is list and len(r)==4+len(GRID_LIMITS) and r[2]==ARITHMETIC:
        return (vector(r,len(r)) and r[1]<=2 and 0<r[3]<=STEP_LIMIT and
                all(x<=limit for x,limit in zip(r[4:],GRID_LIMITS)) and 0<r[5]<=r[4] and
                r[6]>0 and r[8]<=r[5] and 0<sum(r[9:12])<=32)
    if type(r) is list and len(r)==8 and r[2]==TIMING:
        return (vector(r,8) and r[1]<=2 and 0<r[3]<=STEP_LIMIT and
                0<sum(r[4:7])<=r[7])
    if type(r) is list and len(r)==4 and r[2]==ERROR:
        return vector(r,4) and r[1]<=2 and r[3]<len(ERROR_NAMES)
    return (type(r) is list and len(r) in (3,len(ROW_LIMITS)-2,len(ROW_LIMITS)-1,len(ROW_LIMITS)) and
            all(valid(n,h) for n,h in zip(r,ROW_LIMITS)) and
            (len(r)<18 or r[3]==1 and r[17]>0 and (r[17] in (3,4))==bool(r[14])) and
            (r[2]==DEC)==(len(r)>3) and (0<r[2]<len(SIGNALS) or DEC<=r[2]<=PENDING))

def checked(d):
    return (type(d) is dict and d.keys()==set(COUNTS)|{'phases','perf','rows'} and
            all(valid(d[k],h) for k,h in zip(COUNTS,BOUNDS)) and d['version']==1 and
            (d['phases']==[] or vector(d['phases'],12)) and
            (d['perf']==[] or vector(d['perf'],6)) and
            type(d['rows']) is list and len(d['rows'])<=(TEST_CAP if d['client']>=60 else CAP)
            and all(row_ok(r) for r in d['rows']))

def read(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        meta=os.fstat(fd)
        if not (stat.S_ISREG(meta.st_mode) and meta.st_uid==os.getuid() and
                meta.st_mode&0o077==0 and 0<meta.st_size<=LIMIT):
            raise ValueError()
        return json.loads(os.read(fd,LIMIT+1))
    finally:os.close(fd)

def save(path,data):
    raw=json.dumps(data,ensure_ascii=True,separators=(',',':')).encode('ascii')
    if len(raw)>LIMIT:raise ValueError()
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.tmp-',delete=False) as t:
        temp=Path(t.name)
        try:
            t.write(raw);t.close()
            os.replace(temp,path)
        finally:temp.unlink(missing_ok=True)

def stamp():
    return time.time_ns()//1000000

class Store:
    def __init__(self,home):
        self.base=Path(home)/'verloop'
    @contextlib.contextmanager
    def lock(self,wait=True):
        self.base.mkdir(mode=0o700,parents=True,exist_ok=True)
        fd=os.open(self.base,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            st=os.fstat(fd)
            if st.st_uid!=os.getuid() or st.st_mode&0o077:raise PermissionError()
            fcntl.flock(fd,fcntl.LOCK_EX|(0 if wait else fcntl.LOCK_NB))
            yield
        finally:os.close(fd)
    def state(self):
        try:entry=read(self.base/'state')
        except FileNotFoundError:return 1,0
        if type(entry) is not list or len(entry)!=2 or not valid(entry[0],1) or not valid(entry[1],10**18):
            raise ValueError()
        return tuple(entry)
    def files(self,clean=False):
        now=stamp()
        result=[]
        for path in self.base.iterdir():
            if path.name.startswith('.tmp-') and not path.is_dir():
                path.unlink(missing_ok=True)
            if not FILENAME.fullmatch(path.name):continue
            if (clean or path.is_symlink() or
                now-int(path.name.partition('-')[0])>=HOURS*3600000):
                path.unlink(missing_ok=True)
            else:result.append(path)
        result.sort(key=lambda p:tuple(map(int,p.stem.split('-'))),reverse=True)
        for path in result[KEEP:]:path.unlink(missing_ok=True)
        return result[:KEEP]
    def forget_replays(self):
        if (self.base/'replay-on').exists():
            import private_debug
            private_debug.purge(self)
    def change(self,cmd):
        with self.lock():
            try:on,old=self.state()
            except (OSError,ValueError,RecursionError):on,old=0,0
            if cmd=='aan' and on:return
            if cmd=='aan':on=1
            if cmd=='uit':on=0
            # Every clear rotates a generation, invalidating all open writers.
            save(self.base/'state',[on,(old+1)%10**18])
            self.forget_replays()
            (self.base/'test').unlink(missing_ok=True)
            self.files(clean=True)
    def testing(self,generation):
        # A local, explicit choice survives reconnection. Binding the flag
        # to the generation invalidates it on clear or global opt-out.
        if generation is None:return False
        try:value=read(self.base/'test')
        except (ValueError,OSError,RecursionError):return False
        return vector(value,1) and value[0]==generation
    def test_mode(self,enabled):
        with self.lock():
            on,generation=self.state()
            if enabled and on:
                save(self.base/'test',[generation])
                return True
            self.forget_replays()
            (self.base/'test').unlink(missing_ok=True)
            return False
    def clear_tests(self):
        with self.lock():
            on,old=self.state()
            save(self.base/'state',[on,(old+1)%10**18])
            self.forget_replays()
            (self.base/'test').unlink(missing_ok=True)
            for path in self.files(clean=not on):
                d=read(path)
                if not checked(d):continue
                rows=[r for r in d['rows'] if r[2] not in (TEST,TIMING,ARITHMETIC,MENU)]
                if len(rows)<len(d['rows']):
                    d['events']-=len(d['rows'])-len(rows)
                    d['rows']=rows if len(rows)<=CAP else rows[:FIRST]+rows[-TAIL:]
                    save(path,d)
    def recent(self):
        with self.lock():
            on,_=self.state()
            out=[]
            for path in self.files(clean=not on):
                try:
                    d=read(path)
                    if checked(d):out.append(d)
                    else:path.unlink(missing_ok=True)
                except (ValueError,OSError,RecursionError):path.unlink(missing_ok=True)
            return on,out
    def enabled_generation(self):
        # A concurrent reader holds the directory lock but never edits the
        # state in place. A later write must still match this generation.
        try:
            with self.lock(False):on,generation=self.state()
        except BlockingIOError:
            on,generation=self.state()
        return generation if on else None
    def commit(self,d,generation,path):
        with self.lock(False):
            on,current=self.state()
            if not on or generation!=current or stamp()-d['start']>=HOURS*3600000:return None
            if path is not None and not path.exists():return None
            d['touched']=stamp()
            if not checked(d):raise ValueError()
            fresh=path is None
            if fresh:
                # Claim the name and save the first batch in one transaction.
                prefix=str(d['start'])+'-'
                files=self.files()
                n=max((int(p.stem.split('-')[1]) for p in files if p.name.startswith(prefix)),default=-1)+1
                if n>999999:return None
                path=self.base/(prefix+str(n)+'.json')
            save(path,d)
            if fresh and len(files)>=KEEP:self.files()
            return path

class Trace:
    def __init__(self,home):
        self.store=Store(home)
        self.d=None
        self.path=None
        self.generation=None
        self.point=0
        self.slot=0
        self.scene=None
        self.flushed=-1.
        self.pending=[]
        self.private=None
        self.replay_ticket=None
        self.arm_replay()
    def arm_replay(self):
        if not (self.store.base/'replay-on').exists():
            self.replay_ticket=None
            return
        try:
            import private_debug
            with self.store.lock(False):
                ticket=private_debug.active(self.store)
            if ticket!=self.replay_ticket:self.replay_ticket=private_debug.session(self.store)
        except Exception:self.replay_ticket=None
    def replay(self,shape,op,images,choice):
        if self.private is None or not vector(shape,7) or not shape[2]<=shape[1]<=shape[0]<=8192:return
        try:
            import private_debug
            private_debug.snapshot(self,self.private,op,images,choice)
        except Exception:pass  # Never interrupt an action or disable numeric diagnostics.
    def begin(self,client,start):
        self.d={k:0 for k in COUNTS}
        self.d.update(version=1,start=stamp(),client=num(client,999),kind=num(start,4),
                      phases=[],perf=[],rows=[])
        self.path=None
        self.generation=self.store.enabled_generation()
        self.testing=client>=59 and self.store.testing(self.generation)
        self.private=None
        if self.testing and start==1:
            self.arm_replay()
            self.private=self.replay_ticket
        self.slot=self.point=0
        self.scene=None
        self.flushed=-1.
    def flush(self,force=False,ending=False):
        if self.d is None or self.generation is None:return
        now=time.monotonic()
        if not force and now-self.flushed<1.0:return
        try:
            self.path=self.store.commit(self.d,self.generation,self.path)
            if self.path is None:self.generation=None
            self.flushed=now
        except BlockingIOError:
            if ending:
                # This numeric snapshot is immutable once the task ends.
                # Retry only in the link's idle loop. Never wait for a reader
                # or repeat an action because the recorder was busy.
                self.pending.append((now+3.,self.d,self.generation,self.path))
                del self.pending[:-3]
    def retry(self):
        while self.pending:
            until,d,generation,path=self.pending[0]
            if time.monotonic()<until:
                try:self.store.commit(d,generation,path)
                except BlockingIOError:return
            self.pending.pop(0)
    def event(self,row):
        if self.generation is None or not row_ok(row):return
        d=self.d
        self.slot=row[1]
        d['events']+=1
        d['ms']=max(d['ms'],row[0])
        limit=TEST_CAP if self.testing and d['client']>=60 else CAP
        if len(d['rows'])>=limit:del d['rows'][FIRST]
        d['rows'].append(row)
        e=row[2]
        if e==14:d['changes']+=1
        if e==18:d['no_effect']+=1
        if e==20:d['late']+=1
        if e in (13,15,55,56):d['reject']+=1
        if e==44:d['gaps']+=1
        if e in (37,38,39,40):d['source']=e-36
    def take(self,client,batch,tick,slot,stop=False):
        # A regular app action, a resumed task and a stop-only quick intent
        # can all be the first message delivered by Android.
        if type(batch) is not list or len(batch)>32:batch=[]
        rows=[r[:] for r in batch if vector(r,3) and 0<r[2]<len(SIGNALS) and r[1]<=2]
        start=rows[0][2] if rows and 1<=rows[0][2]<=4 else 0
        if start or self.d is None:
            if self.d is not None:self.end(20)
            self.begin(client,start)
        d=self.d
        if self.generation is None:return
        if not stop:
            d['tick']=num(tick,STEP_LIMIT)
            d['status']=d['gate']=0
        if not rows and client>=31:
            d['gaps']+=1
        for row in rows:
            if row[0]<self.point:
                d['gaps']+=1
                continue
            self.point=row[0]
            self.event(row)
        if not stop:
            self.slot=num(slot,2)
            if not rows or rows[-1][2]!=43:self.event([self.point,self.slot,PENDING])
            self.flush(d['tick']==1)
    def menu(self,elapsed,values):
        if (self.d is not None and self.generation is not None and self.testing and
                valid(elapsed) and vector(values,len(MENU_LIMITS)) and self.store.testing(self.generation)):
            self.event([min(MAX,self.point+elapsed),self.slot,MENU,self.d['tick'],*values])
    def arithmetic(self,elapsed,values):
        if (self.d is not None and self.generation is not None and self.testing and
                valid(elapsed) and vector(values,len(GRID_LIMITS)) and self.store.testing(self.generation)):
            self.event([min(MAX,self.point+elapsed),self.slot,ARITHMETIC,self.d['tick'],*values])
    def timing(self,elapsed,nanoseconds):
        if (self.d is None or self.generation is None or not self.testing or not valid(elapsed) or
                type(nanoseconds) is not list or len(nanoseconds)!=3 or not self.d['tick'] or
                not all(valid(n,(elapsed+1)*1000000) for n in nanoseconds)):return
        split=[n//1000000 for n in nanoseconds]
        if 0<sum(split)<=elapsed and self.store.testing(self.generation):
            self.event([min(MAX,self.point+elapsed),self.slot,TIMING,self.d['tick'],*split,elapsed])
    def choice(self,action,option,reason,local,elapsed,reached,total,needs,receipt,available,visual,cause=0,scan='',start=0):
        if self.d is None or self.generation is None:return
        d=self.d
        act=code(action,ACTION)
        ms=num(elapsed)
        why=code(reason,REASONS)
        reading=code(scan,SCAN) if visual is True else 0
        self.event([min(MAX,self.point+ms),self.slot,DEC,d['tick'],int(local is True),act,
                    code(option,OPTION),why,ms,num(reached,96),num(total,96),
                    num(needs,2047),num(receipt,3),num(available,200),int(visual is True),num(cause,len(CAUSE)-1)]+
                   ([reading,num(start,len(IMAGE_START)-1)] if start else [reading] if reading else []))
        if cause!=9:d['local' if local is True else 'model']+=1
        d['decision_ms']=min(MAX,d['decision_ms']+ms)
        if ms>d['max_ms']:d['slowest'],d['max_ms']=d['tick'],ms
        if act==2:d['wait']+=1
        if why in (2,3,4,5) and cause!=9:d['retries']+=1
        self.flush()
    def phase(self,gate):
        if self.d is None or self.generation is None or not valid(gate,5):return
        old=self.d['gate']
        self.d['gate']=gate
        self.flush(0<gate<5 or 0<old<5)
    def compare_scene(self,op,images,options):
        # Only Android's previously authorized and masked app window. Do not
        # initiate capture, query a view, keep bytes or put labels in the log.
        old,self.scene=self.scene,None
        if (not op or op.get('vision') is not True or op.get('task') is not True or
                op.get('mode')!='assist' or not images or len(images)!=1 or
                type(op.get('run')) is not str or len(op['run'])!=32 or
                op.get('current')!=self.slot or op.get('tick')!=self.d['tick'] or
                not self.store.testing(self.generation)):return []
        tick=self.d['tick']
        def digest(raw):return hashlib.blake2s(raw,digest_size=16).digest()
        scope=(digest(op['run'].encode()),self.slot)
        key=digest(images[0])
        names=[o['label'] for o in options]+list(op.get('seen',()))+list(op.get('routeTitles',()))
        texts=frozenset(digest(t.encode()) for t in names if t)
        controls=tuple((digest((o['type']+'\n'+o['label']).encode()),tuple(o.get('rect',()))) for o in options)
        self.scene=(scope,tick,key,texts,controls)
        if not old or old[0]!=scope or old[1]+1!=tick:return [1,len(texts),0,0,0,0]
        _,_,last,prior,buttons=old
        moved=sum(1 for token,rect in controls if rect and any(k==token and box for k,box in buttons)
                  and (token,rect) not in buttons)
        same=key==last and texts==prior and controls==buttons
        return [2 if key==last else 3,len(texts),len(texts-prior),len(prior-texts),moved,int(same)]
    def profile(self,shape,goal,options,index,elapsed,op=None,images=None,retained=0):
        if self.d is None or self.generation is None or not self.testing or self.d['kind'] in (2,3):return
        if not (vector(shape,7) and shape[2]<=shape[1]<=shape[0]<=8192 and
                isinstance(options,list) and len(options)<=32 and all(type(o) is dict for o in options)
                and isinstance(goal,str)):return
        # Derive categories, redact all arguments. The trace owns no
        # references to orders, controls or Android payloads after return.
        mask=sum(1<<i for i,p in enumerate(AIM_PATTERNS) if p.search(goal[:1200]))
        kinds=[o.get('type') for o in options]
        index=num(index,len(options))
        role=num(options[index-1].get('role'),6) if index else 0
        extra=self.compare_scene(op,images,options)
        if extra and self.d['client']>=82:
            # An explicit zero also matters when all the labels were masked.
            areas=op.get('regions') or []
            if not vector(areas,len(kinds)) or any(n>4 for n in areas):areas=[]
            readout=op.get('readout')
            extra.extend([len(readout) if type(readout) is list and len(readout)<=18 else 0,
                          *(areas.count(n) for n in range(1,5)),areas[index-1] if areas and index else 0,
                          num(retained,8),int(op.get('afterShield') is True)])
        self.event([min(MAX,self.point+num(elapsed)),self.slot,TEST,self.d['tick'],mask,*shape,len(kinds),
                    kinds.count('input')+kinds.count('write'),kinds.count('scroll'),
                    sum(o.get('content') is True for o in options),index,role,*extra])
    def error(self,stage=0,elapsed=0):
        if self.d is None or self.generation is None:return
        self.event([min(MAX,self.point+num(elapsed)),self.slot,ERROR,num(stage,len(ERROR_NAMES)-1)])
        self.flush(True)
    def end(self,reason):
        self.private=None
        self.scene=None
        if self.d is None:return
        try:
            self.d['status']=num(reason,len(REPORT)-1)
            self.d['gate']=0
            self.flush(True,ending=True)
        finally:self.d=self.path=self.generation=None
    def stop(self,client,batch,report,count,perf,phases):
        self.scene=None
        status=code(report,REPORT)
        if not status or not valid(count,100000):return
        self.take(client,batch,0,0,True)
        d=self.d
        d['steps']=count
        if (vector(perf,6) and perf[0]>=perf[3]+perf[4]+perf[5] and perf[1]<=STEP_LIMIT):
            d['perf']=perf[:]
            d['ms']=perf[0]
            d['known']=1
            if vector(phases,12) and sum(phases)==perf[0] and phases[2:5]==perf[3:]:
                d['phases']=phases[:]
        if report=='pauze':
            d['status']=status
            d['gate']=3
            self.flush(True)
        else:self.end(status)


LABEL = ('taak','taak','oefening','meekijken','direct')
BASIS = ('','oefendoel op toestel','modelantwoord','controle op toestel','doel niet bevestigd')
TROUBLE = {
    13:'Android gaf geen bruikbare uitvoering terug.',
    14:'Het scherm veranderde vóór de tik. De stap is verworpen.',
    15:'De agent voorkwam een herhaling.',
    16:'De app gaf een onvolledig scherm door.',
    17:'Op het scherm waren geen bruikbare knoppen.',
    18:'Na de actie bleef het scherm gelijk.',
    19:'De pagina bleef veranderen.',
    20:'Een antwoord kwam na de tijdslimiet.',
    29:'De vensteropname kwam te laat.',
    30:'Een controle hield de volgende actie tegen.',
    89:'De privacycontrole schermde het venster af.',
    90:'Het actieve venster was niet meer beschikbaar.',
    91:'Het voorstel paste niet bij de huidige opties of invoerregels.',
    92:'De voorgestelde stap viel buiten de leesopdracht.',
    93:'Android markeerde een veld of element als gevoelig.',
    94:'Een zichtbaar onderdeel hoorde bij een ander venster of een andere app.',
    95:'Een invoerveld had geen bruikbare grenzen voor afscherming.',
    96:'Een beschrijving of invulhint wees op privégegevens.',
    97:'Zichtbare tekst wees op privégegevens.',
    31:'Het gekozen venster was niet meer actief.',
    32:'De tijd voor deze taak verstreek.',
    41:'De STOP-knop bedekte het gekozen doel.',
    42:'De beslissing kwam niet bruikbaar terug.',
    46:'De app bleef wachten zonder aantoonbaar resultaat.',
    50:'Er was geen bruikbaar vensterbeeld.',
    51:'De bediening of de koppeling viel weg.',
    55:'De getypte tekst is niet exact teruggelezen.',
    56:'De zoektoets was niet beschikbaar of werd geweigerd.',
    57:'Alleen het zoekveld of de invoer was zichtbaar.',
    62:'De app bleef een lege laadpagina tonen.',
    71:'Android gaf een onvolledige pagina. Ik heb de observatie verworpen.',
    72:'De pagina had meer dan 8192 onderdelen.',
    73:'De volledige pagina kwam te langzaam binnen.',
    74:'De app veranderde tijdens de schermcontrole.',
    75:'Android kon de pagina niet uitlezen.',
    ERROR:'Een beslisronde gaf een fout terug.'
}
SUCCESS=(1,5,6,7,8)
SHORT=(0,2,3,14,15,16)
def quiet_too_long(d):
    return d['status'] in (0,3) and stamp()-d['touched']>180000
def issue(d):
    return d['status'] not in SUCCESS+SHORT or quiet_too_long(d)
def secs(ms):
    if ms<1000:return str(ms)+' ms'
    return ('%.2f s'%(ms/1000)).replace('.',',')
def version(client):
    return '%d.%d'%(4+client//10,client%10) if 10<=client<=99 else str(client)
def result(d):
    value=d['status']
    if quiet_too_long(d):return 'geen nieuw signaal'
    if value==0:
        return GATE[d['gate']] or STATUS[0]
    if value==1:
        if d['source']==2:return 'klaar volgens model'
        if d['source']==3:return 'gecontroleerd op toestel'
        if d['source']==4:return 'doel niet bevestigd'
        if d['source']==0:return 'klaar gemeld zonder eindcontrole'
    return STATUS[value]
def actions(n):return '1 actie' if n==1 else '%d acties'%n
def label(d):
    moment=time.strftime('%H.%M',time.localtime(d['start']/1000))
    return '%s  %s  ·  %s  ·  %s'%(moment,LABEL[d['kind']],result(d),secs(d['ms']))
def major(d):
    total=d['phases']
    if not any(total):return ''
    i=max(range(len(total)),key=total.__getitem__)
    return PHASE[i]+' '+secs(total[i])
def detail(row):
    at,app,kind=row[:3]
    if kind==DEC:
        n,local,act,opt,why,ms,yes,all_,missing,change,available,visual,cause=row[3:16]
        if cause==9:return '%d %s · %s'%(n,CAUSE[cause],secs(ms))
        text=DECISIONS[act]
        if opt and act==1:text=KINDS[opt]
        if why and cause!=15:text+=' ('+REASONS[why]+')'
        if cause:text+=' · '+CAUSE[cause]
        if len(row)>=17 and row[16]:text+=' · '+SCAN_LABEL[row[16]]
        if yes or all_:text+=' · %d/%d'%(yes,all_)
        if change==2:text+=' · vorige stap onzeker'
        if change==3:text+=' · bijsturing'
        return '%d %s · %s · %s'%(n,'lokaal' if local else 'model',text,secs(ms))
    if kind==MENU:
        tick,window,button,offered,count,through,stable,check=row[3:]
        text='%d menu'%tick
        if button:text+=' · naam hoort bij knop'
        if check:text+=' · '+CHECKS_MENU[check]
        if offered:text+=(' · nieuw plan gevraagd' if offered==2 else ' · plan aangeboden')
        if count:
            text+=' · %d voorspeld'%count
            if through:text+=' · tussenstap'
            if stable:text+=' · vast herkenningspunt'
        return text
    if kind==ARITHMETIC:
        return ('%d rekentabel · %d rijen, %d na samenvoegen, %d kolommen, %d filters, %d over · '
                '%d tellingen, %d sommen, %d cellen%s')%(
            *row[3:12],' · ook getallen van model' if row[12] else '')
    if kind==TIMING:
        return '%d Codex · opstart %d ms · schrijven %d ms · antwoord ophalen %d ms · overig %d ms'%(
            row[3],*row[4:7],row[7]-sum(row[4:7]))
    if kind==TEST:return test_detail(row)
    if kind==ERROR:return 'fout bij beslissing'+(' · '+ERROR_NAMES[row[3]] if len(row)>3 else '')
    if kind==PENDING:return 'beslissing gevraagd'
    return SIGNALS[kind]
def verdict(d):
    rows=d['rows']
    found=[]
    step=next((r for r in reversed(rows) if r[2]==DEC),None)
    first=next((r for r in rows if r[2]==DEC and r[3]==1),None)
    if first and len(first)==18 and first[17]:found.append('Beeld  ·  '+IMAGE_START[first[17]])
    decisions=[r for r in rows if r[2]==DEC]
    if issue(d) and decisions:
        if not any(r[14] for r in decisions) and (not first or len(first)<18):
            found.append('Geen vensterbeeld in de geregistreerde beslissingen.')
        if any(r[15]==12 for r in decisions):
            found.append('Zoekterm afgewezen vóór uitvoering.')
        tail=[]
        for r in reversed(decisions):
            if r[5] not in (2,4) or tail and any(
                r[0]<=event[0]<tail[-1][0] and event[2] in (5,6,7,9,10,11,12) for event in rows):break
            tail.append(r)
        if len(tail)>=2:
            found.append('Laatste %d beslissingen zonder bedieningsactie  ·  %s'%(len(tail),secs(sum(r[8] for r in tail))))
    if step and issue(d) and step[11]:
        names=[name for k,name in enumerate(MISSING) if step[11]&(1<<k)]
        found.append('Nog open bij laatste beslissing  ·  '+', '.join(names))
    error=next((r for r in reversed(rows) if r[2]==ERROR and len(r)>3),None)
    if error:found.append(detail(error))
    problem=next((r for r in reversed(rows) if r[2] in TROUBLE),None)
    if problem:
        later=any(r[0]>problem[0] and r[2] in (5,6,7,9,10,11,12) for r in rows)
        found.append(('Onderweg  ·  ' if later or d['status'] in SUCCESS else 'Laatste signaal  ·  ')+TROUBLE[problem[2]])
    cause=next((r[15] for r in reversed(rows) if r[2]==DEC and r[15]),0)
    if cause:found.append('Bijgestuurd  ·  '+CAUSE[cause])
    if d['source']:
        what=BASIS[d['source']]
        if d['source'] in (2,3):
            fact=next((SIGNALS[r[2]] for r in reversed(rows) if 33<=r[2]<=36),'')
            if fact:
                # Foreground or page-label evidence alone cannot verify the
                # model's conclusion. Keep that distinction in the history.
                what+=(' · Android bevestigde alleen · ' if d['source']==2 else ' · ')+fact
        found.append('Eindcontrole  ·  '+what)
    if d['gaps']:found.append('Een deel van de meting ontbreekt.')
    if not d['status'] or d['status'] in (20,21) or quiet_too_long(d):found.append('Geen eindcontrole ontvangen.')
    return found
def show(d,full=False):
    lines=[label(d)]
    count=actions(d['steps']) if d['known'] else ('ronde %d'%d['tick'])
    lines.append('v%s  ·  %s  ·  %d model  ·  %d lokaal'%(version(d['client']),count,d['model'],d['local']))
    lines.extend(verdict(d))
    if d['perf']:lines.append('%d schermcontroles  ·  %d keer wachten  ·  %d herstelkeuzes'%(d['perf'][2],d['wait'],d['retries']))
    if major(d):lines.append('Meeste tijd  ·  '+major(d))
    if d['slowest']:lines.append('Traagste keuze  ·  ronde %d in %s'%(d['slowest'],secs(d['max_ms'])))
    if full and d['phases']:
        lines.extend('  '+name+'  '+secs(n) for name,n in zip(PHASE,d['phases']) if n)
    rows=d['rows']
    if not full:rows=[r for r in rows if r[2] not in (43,58,52)][-10:]
    if rows:lines.append('')
    for j,r in enumerate(rows):
        if full and j==FIRST and d['events']>len(rows):
            lines.append('  … %d eerdere signalen overgeslagen …'%(d['events']-len(rows)))
        prefix=('%7.2f'%(r[0]/1000)).replace('.',',')
        lines.append('%s  %s  %s'%(prefix,'ABC'[r[1]],detail(r)))
        if full and r[2]==DEC:
            lines.append('            %d opties%s'%(r[13],' · met beeld' if r[14] else ''))
    if len(rows)>0:lines+=['','Tijd in seconden. A, B en C gelden per taak.']
    if not full:lines.append('Alle stappen met ai logs 1')
    return lines
def decision_times(rows):
    """Fold continued waits into one decision. Never bill them as local work."""
    model=[];local=[];held=total=0
    for r in rows:
        if r[2]!=DEC:continue
        if r[15]==9:
            held+=r[8];total+=r[8];continue
        if r[4]:local.append(r[8])
        else:model.append(r[8]+held)
        held=0
    return model,local,total

def latency(tasks):
    # The first decision often includes thread creation. Keep local work,
    # first responses and further calls separate. The ring may have rolled
    # over or missed a step. Only include complete sets of decision times.
    first=[];later=[];local=[];omitted=0
    for d in tasks:
        if not d['status'] or d['gaps'] or d['events']>len(d['rows']):
            omitted+=1;continue
        calls,fast,_=decision_times(d['rows'])
        if len(calls)!=d['model'] or len(fast)!=d['local']:
            omitted+=1;continue
        first.extend(calls[:1]);later.extend(calls[1:]);local.extend(fast)
    lines=[]
    for label,values in (('Eerste modelkeuze',first),('Volgende modelkeuzes',later),('Lokale keuzes',local)):
        if not values:continue
        values.sort()
        n=len(values)
        median=(values[n//2]+values[(n-1)//2]+1)//2
        lines.append('%s  ·  %d×  ·  mediaan %s  ·  P95 %s'%(
            label,n,secs(median),secs(values[(95*n-1)//100])))
    if lines and omitted:lines.append('Onvolledige metingen buiten de tijden gehouden  ·  %d'%omitted)
    return lines

def outcome(d):
    """Classify finished Android tasks by evidence, not decision count or duration.

    A readback of text and a direct app launch have narrow device receipts.
    Matching a label or a search snippet cannot verify a research answer.
    """
    if d['kind'] not in (1,4):return None
    status=d['status']
    if status==2:return 'STOP'
    if status in (0,3) and not quiet_too_long(d):return 'bezig'
    if status in (14,15,16):return 'keuze of toegang nodig'
    if status!=1 or d['source']==4:return 'niet afgerond'
    if d['source']==2:return 'alleen modelclaim'
    if d['source']==3 and not d['gaps'] and d['known'] and d['steps']:
        signals=[r[2] for r in d['rows'] if 0<r[2]<len(SIGNALS)]
        # Never borrow an intermediate check from earlier in the run.
        if signals[-2:]==[33,39] or (d['kind']==4 and signals[-2:]==[36,39]):
            return 'bevestigd'
    return 'onvoldoende bewijs'

def practical(tasks,details=False):
    items=[(d,outcome(d)) for d in tasks if d['kind'] in (1,4)]
    if not items:return ['Geen echte bedieningsopdrachten in de recente geschiedenis.'] if details else []
    counts=[label for _,label in items]
    n=len(items)-counts.count('bezig')-counts.count('STOP')
    good=counts.count('bevestigd')
    score=('%d/%d bevestigd (%s%%)'%(good,n,('%.1f'%(100*good/n)).replace('.',','))) if n else 'nog geen eindmeting'
    lines=['Echte opdrachten  ·  '+score]
    other=['%d %s'%(counts.count(k),k) for k in ('niet afgerond','alleen modelclaim','onvoldoende bewijs',
           'keuze of toegang nodig','STOP','bezig') if k in counts]
    if other:lines.append('  ·  '.join(other))
    if details:
        lines.append('Alleen recente bediening. Oefeningen, meekijken, actieve taken en STOP tellen niet mee in het percentage.')
        lines.append('Alleen exact teruggelezen invoer en direct bevestigde appstarts tellen als bewezen. Onbekend blijft in de noemer.')
        for d,kind in items:
            lines.append('%s  v%s  ·  %s  ·  %s  ·  %s'%(
                time.strftime('%H.%M',time.localtime(d['start']/1000)),version(d['client']),kind,
                actions(d['steps']) if d['known'] else 'acties onbekend',secs(d['ms'])))
    return lines

def compare(tasks):
    ordinary=[d for d in tasks if d['kind']!=2]
    base=ordinary or tasks
    completed=[d for d in base if d['status'] in SUCCESS]
    blocked=[d for d in base if issue(d)]
    samples=[d for d in base if d['phases']]
    noun=('taak' if len(base)==1 else 'taken') if ordinary else ('oefening' if len(base)==1 else 'oefeningen')
    verified=sum(d['source'] in (1,3) for d in completed)
    inferred=sum(d['source']==2 for d in completed)
    lines=practical(tasks)+['%d %s  ·  %d als afgerond gemeld  ·  %d onderbroken'%(len(base),noun,len(completed),len(blocked))]
    if completed:
        lines.append('%d met toestelcontrole  ·  %d volgens model'%(verified,inferred))
        unknown=len(completed)-verified-inferred
        if unknown:lines.append('%d zonder bevestiging'%unknown)
    if ordinary and len(base)<len(tasks):lines.append('Oefeningen zijn apart gehouden.')
    if samples:
        sums=list(map(sum,zip(*(r['phases'] for r in samples))))
        if sum(sums):
            for i in sorted(range(len(sums)),key=lambda i:-sums[i])[:3]:
                if sums[i]:lines.append('%s  ·  %s  ·  %d%%'%(PHASE[i],secs(sums[i]),round(100*sums[i]/sum(sums))))
    lines.extend(latency(base))
    for name,key in (('scherm gewijzigd vóór uitvoering','changes'),('geen zichtbaar effect','no_effect'),
                     ('actie geweigerd of geblokkeerd','reject'),('te laat','late'),('wachten','wait'),('herstelkeuze','retries')):
        n=sum(d[key] for d in base)
        if n:lines.append(str(n)+'× '+name)
    if blocked:
        lines.append('Recentste onderbreking  ·  '+label(blocked[0]))
        lines+=verdict(blocked[0])
    return lines
def speed(d):
    # All data originate in the numeric ring buffer. In a long run the
    # preserved history can be incomplete. Never invent zero approvals or
    # divide elapsed time by taps and call it a phone reaction time.
    rows=d['rows']
    partial=d['events']>len(rows) or d['gaps']>0
    out=['AI-knop '+version(d['client'])+'  ·  '+label(d)]
    if d['known']:out.append(actions(d['steps']))
    if partial:out.append('Een deel van de meetgegevens ontbreekt')
    timed=[r for r in rows if r[2]==TIMING]
    if timed:
        # Pipe reads include transport, provider queueing and model work.
        # These are observed times, not an estimate of inference latency.
        out.append('Codex in %d gemeten rondes  ·  opstart %s  ·  schrijven %s  ·  antwoord ophalen %s'%(
            len(timed),*(secs(sum(r[i] for r in timed)) for i in (4,5,6))))
    model,_,total=decision_times(rows)
    if total:out.append('Wachten op dezelfde Codex-aanvraag  '+secs(total))
    if model and len(model)<d['model']:
        out.append('%d modelkeuzes in totaal'%d['model'])
        out.append('Tijden beschikbaar voor %d van %d'%(len(model),d['model']))
    if model:
        if len(model)==1:out.append('1 modelkeuze in '+secs(model[0]))
        else:out.append('%d modelkeuzes, gemiddeld %s, maximaal %s'%(
            len(model),secs(round(sum(model)/len(model))),secs(max(model))))
        out.append('%d van %d binnen 1 s'%(sum(ms<1000 for ms in model),len(model)))
    elif d['model']:out.append(str(d['model'])+' modelkeuzes')
    elif d['known'] and not partial:out.append('Geen modelkeuzes')
    if d['local']:out.append(str(d['local'])+' lokale keuzes in Termux')
    scans=[r[16] for r in rows if r[2]==DEC and len(r)>=17 and r[16]]
    for k in sorted(set(scans),key=lambda j:(-scans.count(j),j)):
        out.append(str(scans.count(k))+'× '+SCAN_LABEL[k])
    if d['perf']:out.append('%d schermcontroles in %s'%(d['perf'][2],secs(d['perf'][3])))
    if d['phases']:
        for k in (3,1,8):
            if d['phases'][k]:out.append(PHASE[k].capitalize()+' '+secs(d['phases'][k]))
    ids=[r[2] for r in rows]
    if 25 in ids or not partial and d['known'] and d['client']>=31:
        reviews=ids.count(25)
        text=('Minstens ' if partial else '')+'%d× Uitvoeren'%reviews
        if d['phases'] and d['phases'][5]:text+=' in '+secs(d['phases'][5])
        out.append(text)
        for k,why in ((67,'dubbele naam'),(68,'geen naam'),(69,'effect onbekend'),(70,'buiten je startkeuze')):
            if k in ids:out.append(str(ids.count(k))+'× '+why)
    for k,why in ((66,'resultaatkaart direct geopend'),(76,'pagina weer beschikbaar'),(82,'knop opnieuw gevonden'),(88,'opnieuw gekeken na verversing')):
        if k in ids:out.append(str(ids.count(k))+'× '+why)
    return out

def test_report(store,short):
    on,records=store.recent()
    if not on:return ['Taaklog staat uit. Typ ‘taaklog aan’ om te meten.']
    for d in records:
        if not any(r[2]==TEST for r in d['rows']):continue
        if not short:return show(d,True)
        rows=[detail(r) for r in d['rows'] if r[2] in (TEST,TIMING,ARITHMETIC,MENU,DEC,ERROR)]
        return [label(d),*verdict(d),*rows[-4:],'Alle stappen in Termux met ai logs test.']
    if store.testing(store.enabled_generation()):return ['Testlog aan. Nog geen gekoppelde test gemeten.']
    return ['Nog geen test gemeten. Typ ‘testlog aan’ en geef een opdracht in de balk.']

def command(store,args):
    if args and args[0].lower() in ('privé','prive'):
        import private_debug
        return private_debug.command(store,args[1:])
    cmd=args[0].lower() if len(args)==1 else 'help' if args else ''
    if cmd=='test':return test_report(store,False)
    if cmd in ('wis','wissen','aan','uit'):
        cmd='wis' if cmd=='wissen' else cmd
        store.change(cmd)
        return [dict(wis='Taakgeschiedenis gewist.',aan='Taakgeschiedenis aan vanaf de volgende taak.',
                     uit='Taakgeschiedenis uit en gewist.')[cmd]]
    if cmd in ('help','-h','--help'):
        return ['ai logs        laatste taak','ai logs 1      alle stappen','ai logs lijst  recente taken',
                'ai logs fout   laatste onderbreking','ai logs praktijk   echte opdrachten','ai logs analyse   uitkomsten en tijden','ai logs uit   uitzetten en wissen',
                'ai logs aan    aanzetten','ai logs wis    wissen','ai logs test   laatste test met schermstructuur',
                'Gewoon taaklog met lokale meetcodes. Voor tijdelijk bewaren van al gedeeld beeld en tekst zie ai logs prive.',
                'Maximaal 12 taken. Na 24 uur opgeschoond bij gebruik.']
    on,records=store.recent()
    if not on:return ['Taakgeschiedenis staat uit. Aanzetten met ai logs aan.']
    if not records:return ['Nog geen gemeten taken.','Info en bediening met ai logs help']
    if cmd=='praktijk':return practical(records,True)
    if cmd=='snelheid':return speed(records[0])
    if cmd in ('lijst','overzicht'):
        return ['%2d   %s'%(i+1,label(d)) for i,d in enumerate(records)]
    if cmd in ('analyse','analyseer'):return compare(records)
    if cmd in ('fouten','fout'):
        d=next((d for d in records if issue(d)),None)
        return show(d,True) if d else ['Geen afgebroken taken in deze geschiedenis.']
    if cmd in ('','live','laatste'):return show(records[0])
    if re.fullmatch(r'[1-9][0-9]?',cmd) and int(cmd)<=len(records):return show(records[int(cmd)-1],True)
    return ['Kies een taak uit ai logs lijst of gebruik ai logs help.']

def mobile(store,option):
    if not valid(option,11) or option==0:raise ValueError()
    if option==8:
        lines=test_report(store,True)
        if (store.base/'replay-on').exists():
            lines.insert(0,command(store,['prive'])[0])
        return '  ·  '.join(lines)[:950]
    if option==9:
        if not store.test_mode(True):return 'Taaklog staat uit. Typ eerst ‘taaklog aan’.'
        return ('Testlog aan tot je ‘testlog uit’ typt. Bij verbonden taken meet ik taaksoort, schermstructuur, voorstellen, tijden en fouten. '
                'Het gewone log bevat geen tekst of beelden. Een apart privélog in Termux stopt en wist ook bij ‘testlog uit’. STOP beëindigt de lopende taak.')
    if option==10:
        store.test_mode(False)
        return 'Testlog uit.'
    if option==11:
        store.clear_tests()
        return 'Testlog uit en de extra gegevens zijn gewist.'
    if option==7:return '  ·  '.join(command(store,['snelheid']))[:950]
    cmd=('','','fout','analyse','uit','aan','wis')[option]
    if option>3:
        out=command(store,[cmd])
    else:
        on,records=store.recent()
        if not on:return 'Taakgeschiedenis uit. Typ ‘taaklog aan’ om te hervatten.'
        if not records:return 'Nog geen gekoppelde taken gemeten.'
        if option==3:return '  ·  '.join(compare(records))[:950]
        if cmd:records=[d for d in records if issue(d)]
        if not records:return 'Nog geen onderbreking gemeten.' if cmd else 'Nog geen gekoppelde taken gemeten.'
        d=records[0]
        out=[label(d)]
        if d['known']:out.append(actions(d['steps']))
        out.extend(verdict(d))
        if major(d):out.append('Meeste tijd  ·  '+major(d))
        recent=[r for r in d['rows'] if r[2]==DEC]
        if recent:
            out.append('Laatste keuzes')
            out.extend('ABC'[r[1]]+' '+detail(r) for r in recent[-3:])
        out.append('Meer met ‘taaklog analyse’. Uitzetten en wissen met ‘taaklog uit’.')
    return '  ·  '.join(out)[:950]

def main():
    os.umask(0o077)
    try:lines=command(Store(Path.home()/'.local/share/ai'),sys.argv[1:])
    except (OSError,ValueError,RecursionError):lines=['Lokale meetgegevens nu niet beschikbaar.']
    print('\n'.join(lines))

if __name__=='__main__':main()

