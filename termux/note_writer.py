"""Write plain text for one explicitly requested NEW note. No app, file, shell or screen tools."""
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
import json,math,re,threading,time
from live_brain import Server,LiveError,Interrupted,valid

MAX_WORDS=20000
MAX_BYTES=320000
MAX_UTF16=180000
def schema(**fields):
    return dict(type='object',additionalProperties=False,required=list(fields),properties=fields)
STRING=dict(type='string')
PLAN=schema(action=dict(type='string',enum=['write','question','explain']),message=STRING,
            brief=STRING,sections=dict(type='array',items=STRING))
PROSE=schema(text=STRING)
class Writer(Server):
    preferred=None
    isolated=True
    turn_timeout=120
    instructions="""Je bent de schrijver voor een nieuwe Samsung-notitie. De telefoon verzorgt het invoeren.
Je levert alleen de gevraagde tekst in de taal van de gebruiker. Gebruik geen tools, bestanden of internet.
Bij 'plan' bepaal je of de gebruiker echt een nieuwe tekst wil laten schrijven in Notities.
Voor een schrijfopdracht kies write, ook bij een zeer lange tekst. Het apparaat verdeelt het werk.
Zet genre, toon, centraal idee en inhoudelijke afspraken in brief. Geef precies het gevraagde aantal
verschillende, samenhangende schrijfopdrachten in sections. Houd elke beschrijving kort en specifiek.
Stel alleen bij ontbrekende essentiële inhoud zoals het onderwerp van een essay met question één vraag in
message. De aanvulling is het antwoord daarop. Als de gebruiker het onderwerp aan jou laat, kies er een.
Kies explain met een korte uitleg in message bij alleen uitleg, ontkenning, onduidelijk doel, een bestaande
notitie aanpassen, geheimen, andere appacties of externe handelingen. Laat sections dan leeg.
Bij 'schrijf' lever je uitsluitend de gevraagde passage zelf in text, in verzorgde alinea's.
Volg de rode draad en de volgorde. Richt je op het vermelde aantal woorden voor alleen deze passage.
Geen inleiding bij een middendeel, geen voorbarige conclusie, herhalingen, markdown, vulling,
verzonnen bronvermeldingen, woordtellers of uitleg over jezelf. Schrijf gewone platte tekst.
Bij letterlijk dicteren behoud je de tekst. Geef alleen een titel als die bij dit genre en deel past."""
    def generate(self,req,form,cancel):
        try:return json.loads(self.structured(req,[],cancel,form))
        except (ValueError,TypeError) as exc:raise LiveError('De tekst was onleesbaar. Probeer opnieuw.') from exc

def words(text):return len(text.split())

def requested(goal):
    m=re.search(r'(?i)(?<![\d.,])(\d+(?:[., ]\d{3})?)\s*(k|duizend)?\s*(?:woorden?|words?)\b',goal)
    if not m:return 0
    digits=re.sub(r'\D','',m[1]).lstrip('0') or '0'
    # Avoid an unbounded int conversion for an accidentally pasted number.
    if len(digits)>len(str(MAX_WORDS)):
        raise LiveError('Kies voor één notitie maximaal 20.000 woorden.')
    n=int(digits)*(1000 if m[2] else 1)
    if not 1<=n<=MAX_WORDS:raise LiveError('Kies voor één notitie maximaal 20.000 woorden.')
    return n

def encode(text):
    if not isinstance(text,str) or not text.strip() or len(text)>MAX_UTF16 or not valid(text.replace('\n',' ').replace('\t',' '),MAX_UTF16):
        raise LiveError('De tekst past niet in een nieuwe notitie.')
    data=text.encode('utf-8')
    if len(data)>MAX_BYTES or len(text.encode('utf-16-le'))>MAX_UTF16*2:
        raise LiveError('De tekst is te groot voor één notitie.')
    return data

def compose(goal,detail,cancel,progress,factory=Writer):
    target=requested(goal)
    total=max(1,math.ceil(target/950))
    deadline=time.monotonic()+1500
    stop=threading.Event()
    def check():
        if cancel():raise Interrupted()
        if time.monotonic()>=deadline:raise LiveError('Schrijven duurde te lang. Probeer een korter stuk.')
    def update(n,count):
        check()
        progress(n,total,count,target)
    update(0,0)
    planner=factory()
    try:
        p=planner.generate(dict(taak='plan',verzoek=goal,aanvulling=detail,aantal_delen=total),PLAN,cancel)
    finally:planner.close()
    check()
    if not isinstance(p,dict):raise LiveError('Geen schrijfplan ontvangen.')
    if p.get('action') in ('question','explain') and valid(p.get('message'),350):
        return dict(answer=p['message'],clarify=p['action']=='question')
    parts=p.get('sections')
    if (p.get('action')!='write' or not valid(p.get('brief'),1600) or not isinstance(parts,list) or
        len(parts)!=total or any(not valid(x,600) for x in parts)):
        raise LiveError('Geen passende indeling voor je tekst ontvangen. Probeer het nog eens.')
    def passage(i,budget):
        params=dict(taak='schrijf',verzoek=goal,aanvulling=detail,brief=p['brief'],indeling=parts,
                    deel=i+1,opdracht=parts[i],woorden_in_dit_deel=budget or 'passend bij de opdracht')
        for attempt in range(2):
            if stop.is_set():raise Interrupted()
            worker=factory()
            try:
                result=worker.generate(params,PROSE,stop.is_set)
                text=result.get('text') if isinstance(result,dict) else None
                encode(text)
                if total>1 and not budget*.65<=words(text)<=budget*1.45:
                    params['correctie']=f'De vorige poging telde {words(text)} woorden. Schrijf opnieuw rond {budget}.'
                    raise LiveError('Een deel had niet de juiste lengte. Probeer opnieuw.')
                return text.strip()
            except LiveError:
                if attempt:raise
            finally:worker.close()
    # Keep one plan, bounded parallel drafting and deterministic order. Only
    # the caller reads the link or reports progress. STOP cancels every worker.
    output=[None]*total
    pool=ThreadPoolExecutor(max_workers=min(3,total))
    pending={}
    count=done=sent=0
    try:
        while done<total:
            check()
            while sent<total and len(pending)<3:
                remaining=target-count-sum(b for _,b in pending.values())
                budget=max(120,min(1600,round(remaining/(total-sent)))) if total>1 else target
                pending[pool.submit(passage,sent,budget)]=(sent,budget)
                sent+=1
            for f in wait(pending,.09,return_when=FIRST_COMPLETED).done:
                index,_=pending.pop(f)
                section=f.result()
                if section in output:raise LiveError('Een tekstdeel werd herhaald. Probeer opnieuw.')
                output[index]=section
                done+=1;count+=words(section)
                update(done,count)
    finally:
        stop.set()
        pool.shutdown(wait=True,cancel_futures=True)
    check()
    return dict(data=encode('\n\n'.join(output)),words=count,target=target)
