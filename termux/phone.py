"""User-directed Android launcher and reviewed searches. No shell evaluation."""
from __future__ import annotations
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json,os,re,sys,subprocess as sp,tempfile,unicodedata
MAIN='android.intent.action.MAIN'
LAUNCHER='android.intent.category.LAUNCHER'
HOME='android.intent.category.HOME'
SEARCH='android.intent.action.SEARCH'
COMPONENT=re.compile(r'([A-Za-z][A-Za-z0-9_]*(?:[.][A-Za-z0-9_]+)*)/([.A-Za-z0-9_$]+)')
PANELS={
 'startscherm':('Startscherm',MAIN),'thuis':('Startscherm',MAIN),
 'instellingen':('Instellingen','android.settings.SETTINGS'),
 'wifi':('Wifi','android.settings.WIFI_SETTINGS'),
 'bluetooth':('Bluetooth','android.settings.BLUETOOTH_SETTINGS'),
 'volume':('Volume','android.settings.panel.action.VOLUME'),
 'geluid':('Geluid','android.settings.SOUND_SETTINGS'),
 'beeldscherm':('Scherm','android.settings.DISPLAY_SETTINGS'),
 'helderheid':('Scherm','android.settings.DISPLAY_SETTINGS'),
 'locatie':('Locatie','android.settings.LOCATION_SOURCE_SETTINGS'),
 'meldingen':('Meldingen','android.settings.NOTIFICATION_SETTINGS'),
 'vliegtuigstand':('Vliegtuigstand','android.settings.AIRPLANE_MODE_SETTINGS'),
 'opslag':('Opslag','android.settings.INTERNAL_STORAGE_SETTINGS'),
 'batterij':('Batterij','android.settings.BATTERY_SAVER_SETTINGS'),
 'internet':('Internet','android.settings.panel.action.INTERNET_CONNECTIVITY'),
 'appbeheer':('Apps','android.settings.MANAGE_APPLICATIONS_SETTINGS'),
 'datum':('Datum en tijd','android.settings.DATE_SETTINGS')
}
PINNED={'ig','insta','instagram','instalite','instagramlite','whatsapp','whatsappbusiness','chatgpt','termux','aiknop'}
ALIASES={}
def alias(names,package,label):
    for name in names.split():ALIASES[name]=(package,label)
alias('insta instagram ig','com.instagram.android','Instagram')
alias('instalite instagramlite','com.instagram.lite','Instagram Lite')
alias('whatsapp whatsappmessenger wapp','com.whatsapp','WhatsApp')
alias('whatsappbusiness','com.whatsapp.w4b','WhatsApp Business')
alias('youtube yt','com.google.android.youtube','YouTube')
alias('youtubemusic ytmusic','com.google.android.apps.youtube.music','YouTube Music')
alias('maps googlemaps','com.google.android.apps.maps','Google Maps')
alias('chrome googlechrome','com.android.chrome','Chrome')
alias('snapchat snap','com.snapchat.android','Snapchat')
alias('telegram','org.telegram.messenger','Telegram')
alias('spotify','com.spotify.music','Spotify')
alias('tiktok','com.zhiliaoapp.musically','TikTok')
alias('facebook fb','com.facebook.katana','Facebook')
alias('gmail','com.google.android.gm','Gmail')
alias('chatgpt','com.openai.chatgpt','ChatGPT')
alias('termux','com.termux','Termux')
alias('aiknop','nl.lokaal.aiknop','AI-knop')
alias('galerij samsunggalerij','com.sec.android.gallery3d','Galerij')
alias('rekenmachine calculator','com.sec.android.app.popupcalculator','Rekenmachine')
alias('mijnbestanden bestanden','com.sec.android.app.myfiles','Mijn bestanden')
alias('camera','com.sec.android.app.camera','Camera')
alias('googlefotos googlephotos','com.google.android.apps.photos','Google Foto’s')
alias('agenda','com.samsung.android.calendar','Agenda')
alias('notities samsungnotes samsungnotities notes','com.samsung.android.app.notes','Samsung Notes')
alias('googlekeep keep keepnotities','com.google.android.keep','Google Keep')
alias('googleagenda googlecalendar','com.google.android.calendar','Google Agenda')

class Unavailable(Exception):pass
def clean(s,limit=90):
    if not isinstance(s,str) or not 0<len(s)<=limit:return False
    if s.isprintable():return True
    return not any(unicodedata.category(c) in ('Cc','Cf','Cs','Zl','Zp') for c in s)
def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalnum())
def spoken(s):
    if not clean(s,160):return None
    s=' '.join(s.strip().split()).rstrip(' .?!')
    if not s or re.search(r'[;|<>\x60\\/$:=]|\b(?:niet|geen|nooit|don.t|never|not|zonder)\b',s,re.I):return None
    if re.match(r'^(?:hoe|waar|wie|wat|waarom|wanneer|waarmee|leg|help|mag|kan ik|kunnen we|is het)\b',s,re.I):return None
    s=re.sub(r'^(?:(?:kun|kan|wil|zou) (?:je|jij) |ik wil (?:graag )?)','',s,flags=re.I)
    s=re.sub(r'^(?:alsjeblieft|even|ff|graag) ','',s,flags=re.I)
    s=re.sub(r' (?:alsjeblieft|a\.?u\.?b|voor mij|voor me|even|ff|graag|nu)$','',s,flags=re.I)
    m=re.fullmatch(r'(?:open|start|ga naar|schakel over naar|naar) (.+)',s,re.I)
    if not m:m=re.fullmatch(r'(.+?) (?:kunnen )?(?:openen|starten|opstarten)',s,re.I)
    if not m:return None
    name=re.sub(r'^(?:(?:even|ff|graag|nu|voor me|voor mij) )?(?:(?:de|het|mijn) )?(?:app )?','',m.group(1).strip(),flags=re.I)
    name=re.sub(r' (?:voor me|voor mij|app|even|ff|nu)$','',name,flags=re.I).strip()
    if not clean(name) or not norm(name) or re.search(r'\b(?:daarna|vervolgens|dan|zodat|stuur|verstuur|betaal|verwijder|en tik|en klik|en ga)\b',name,re.I):return None
    return name

def cmd(*args):
    env=dict(os.environ,PATH='/system/bin:'+os.environ.get('PATH',''))
    # Android rejects requests when the Termux pseudo-terminal is forwarded
    # to the package service. No part of this lookup uses the keyboard.
    try:
        return sp.check_output(['/system/bin/cmd','package',*args],text=True,errors='replace',env=env,
                               stdin=sp.DEVNULL,stderr=sp.PIPE,timeout=12)
    except sp.CalledProcessError as e:
        raise Unavailable('Android kon de applijst niet lezen (code '+str(e.returncode)+').') from e
    except sp.TimeoutExpired as e:
        raise Unavailable('Ophalen van de applijst duurde te lang.') from e
    except OSError as e:
        raise Unavailable('Android kon de applijst niet openen.') from e
def components(package=None):
    args=['query-activities','--user','0','--components','-a',MAIN,'-c',LAUNCHER]
    if package:args+=['-p',package]
    out={}
    for line in cmd(*args).splitlines():
        m=COMPONENT.fullmatch(line.strip())
        if m and (not package or package==m[1]):out.setdefault(m[1],set()).add(m[0])
    return out
def sources():
    result={}
    for line in cmd('list','packages','-f','--user','0').splitlines():
        if line.startswith('package:'):
            apk,sep,package=line[8:].rpartition('=')
            if sep and apk.startswith('/') and apk.endswith('.apk'):result[package]=apk
    return result
def safe_name(s):
    s=s.replace('\u200b','')
    return ' '.join(s.split()) if clean(s,96) and norm(s) else ''
def labels(path):
    if not path:return {}
    try:
        # Some apps contain resource references aapt cannot decode. It still
        # prints the launcher names for these apps before exiting nonzero.
        data=sp.run(['aapt','dump','badging',path],text=True,errors='replace',timeout=6,
                    stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.DEVNULL).stdout
    except (OSError,sp.SubprocessError):return {}
    names={};activities={}
    for line in data.splitlines():
        m=re.fullmatch(r"application-label(-nl(?:-NL)?|-en)?:'(.*)'",line)
        if m and safe_name(m[2]):names[m[1] or '']=safe_name(m[2])
        m=re.match(r"application: label='(.*?)' icon=",line)
        if m and safe_name(m[1]):names.setdefault('',safe_name(m[1]))
        m=re.match(r"launchable-activity: name='([^']+)'\s+label='(.*?)' icon=",line)
        if m and safe_name(m[2]):activities[m[1]]=safe_name(m[2])
    if not names and not activities:return {}
    primary=names.get('-nl-NL') or names.get('-nl') or names.get('') or names.get('-en','')
    return {'title':primary,'names':list(dict.fromkeys(names.values())),'activities':activities}

def valid_cached_info(info):
    if not isinstance(info,dict):return False
    if not info:return True
    names=info.get('names')
    activities=info.get('activities')
    return (isinstance(info.get('title'),str) and isinstance(names,list) and
            all(isinstance(name,str) for name in names) and isinstance(activities,dict) and
            all(isinstance(k,str) and isinstance(v,str) for k,v in activities.items()))

@dataclass(frozen=True)
class Target:
    name:str
    component:str=''
    panel:str=''
    @property
    def package(self):return self.component.split('/')[0]
    def argv(self):
        if self.panel and self.panel in PANELS and not self.component:
            action=PANELS[self.panel][1]
            return ['am','start','-a',action]+(['-c',HOME] if action==MAIN else [])
        if not self.panel and COMPONENT.fullmatch(self.component):
            return ['am','start','-f','0x10200000','--activity-no-animation','-a',MAIN,'-c',LAUNCHER,'-n',self.component]
        raise Unavailable('Geen geldig startpunt.')
    def search_args(self,query):
        if not self.component or self.panel or not COMPONENT.fullmatch(self.component) or not search_text(query):
            raise Unavailable('Gebruik een korte, gewone zoekterm.')
        if re.search('wallet|bank|pay[.]|password|authenticator|termux',self.package,re.I):
            raise Unavailable('Deze app kan ik niet doorzoeken.')
        result=cmd('resolve-activity','--brief','--user','0','-a',SEARCH,'-c','android.intent.category.DEFAULT','-p',self.package)
        if not any(COMPONENT.fullmatch(line.strip()) and line.strip().startswith(self.package+'/') for line in result.splitlines()):
            raise Unavailable('Deze app biedt geen directe zoekingang. Probeer Taak in AI-knop 4.1.')
        return ['am','start','-f','0x10000000','--activity-no-animation','-a',SEARCH,'-p',self.package,'--es','query',query]
    def open(self,cancel=lambda:False,query=None):
        argv=self.argv() if query is None else self.search_args(query)
        if self.component and self.component not in components(self.package).get(self.package,()):
            raise Unavailable('De gekozen app is niet meer beschikbaar.')
        if cancel():return False
        try:
            r=sp.run(argv,stdin=sp.DEVNULL,capture_output=True,timeout=10,text=True,errors='replace')
        except sp.TimeoutExpired as e:
            raise Unavailable('Android bevestigde het startverzoek niet op tijd.') from e
        except OSError as e:
            raise Unavailable('Android kon het startverzoek niet uitvoeren.') from e
        if r.returncode or re.search(r'(?im)^\s*(error|exception|denied|securityexception)|permission denial|unable to resolve|not allowed to start|background activity start denied',r.stdout+r.stderr):
            raise Unavailable('Android kon deze app niet openen. Probeer het in Termux op de voorgrond.')
        return True

def search_text(text):
    return clean(text,120) and text[0].isalnum() and bool(re.fullmatch(r"[\w .,'’?!-]+",text)) and not re.search(
        r'(?i)\d{7,}|\b(?:wallet|bank|pincode|wachtwoord|password|passphrase|herstelwoorden|seed|betaa?l\w*|verstuur\w*)\b',text)

def direct_search(text):
    """Compatibility for the 4.0 app. A local preview is required in Termux."""
    m=re.fullmatch(r'(?i)(?:taak )?zoek (?:in|op) (.+?) naar (.+)',text)
    if m:app,query=m.groups()
    else:
        m=re.fullmatch(r'(?i)(?:taak )?zoek (?:naar )?(.+?) (?:in|op) (.+)',text)
        if not m:return False
        query,app=m.groups()
    if not clean(app,70) or not search_text(query):raise Unavailable('Typ een app en een gewone zoekterm.')
    matches=select(app)
    if len(matches)!=1 or not matches[0].component:raise Unavailable('Kies één duidelijke appnaam.')
    target=matches[0]
    target.search_args(query)
    print('  Zoek ‘'+query+'’ via '+target.name+' ('+target.package+').')
    print('  De app kan deze zoekterm verwerken.')
    if input('  1 starten  ·  Enter terug  ').strip()=='1':
        target.open(query=query)
        print('  Zoekopdracht doorgegeven aan '+target.name+'.')
    return True

def catalog():
    """Only index launchable activities. The local name cache is private to Termux."""
    installed=components()
    if not installed:raise Unavailable('Android gaf geen apps met een starticoon terug.')
    paths=sources()
    folder=Path.home()/'.cache/ai-knop'
    try:folder.mkdir(mode=0o700,parents=True,exist_ok=True);cache_writable=True
    except OSError:cache_writable=False
    file=folder/'namen.json'
    try:old=json.loads(file.read_text())
    except (OSError,ValueError):old={}
    if not isinstance(old,dict):old={}
    now={};jobs=[]
    for pkg in installed:
        apk=paths.get(pkg,'')
        try:stamp=str(os.stat(apk).st_mtime_ns)
        except OSError:stamp=''
        entry=old.get(pkg)
        if isinstance(entry,dict) and entry.get('apk')==apk and entry.get('stamp')==stamp and valid_cached_info(entry.get('info')) and (entry['info'] or entry.get('checked')==3):
            now[pkg]=entry
        else:jobs.append((pkg,apk,stamp))
    def get(job):
        pkg,apk,stamp=job
        return pkg,dict(apk=apk,stamp=stamp,info=labels(apk),checked=3)
    if jobs:
        with ThreadPoolExecutor(max_workers=3) as pool:
            now.update(pool.map(get,jobs))
    if cache_writable and (jobs or set(now)!=set(old)):
        temp=None
        try:
            with tempfile.NamedTemporaryFile('w',dir=folder,delete=False,encoding='utf-8') as stream:
                temp=stream.name
                json.dump(now,stream,ensure_ascii=False)
            os.replace(temp,file)
        except OSError:
            # The cache is optional; the freshly read launcher list is usable.
            pass
        finally:
            if temp:
                try:os.unlink(temp)
                except FileNotFoundError:pass
                except OSError:pass
    entries=[]
    for pkg,items in installed.items():
        rec=now[pkg]['info']
        for item in sorted(items):
            activity=item.split('/')[1]
            if activity.startswith('.'):activity=pkg+activity
            activity_label=rec.get('activities',{}).get(activity,'')
            primary=(activity_label if len(items)>1 else '') or rec.get('title') or activity_label or pkg
            keyset={norm(s) for s in [primary,activity_label]+rec.get('names',[]) if s}
            entries.append((Target(primary,item),keyset))
    return sorted(entries,key=lambda pair:(norm(pair[0].name),pair[0].component))

def select(name,listing=None,substring=False):
    key=norm(name)
    if not clean(name) or not key:return []
    if not substring and key in PANELS:return [Target(PANELS[key][0],panel=key)]
    if not substring and key in ALIASES:
        pkg,title=ALIASES[key]
        options=components(pkg).get(pkg,())
        if len(options)==1:return [Target(title,next(iter(options)))]
        if len(options)>1:
            pool=catalog() if listing is None else listing
            return [x for x,_ in pool if x.component in options]
        if key in PINNED:return []
    pool=catalog() if listing is None else listing
    return [x for x,names in pool if (any(key in s for s in names) if substring else key in names) or x.package==name]

MOVES=re.compile(r'^(?:tik|tap|druk|klik|veeg|swipe|scroll)\s',re.I)
NAVIGATION={
    'terug':'terug','ga terug':'terug','stap terug':'terug','vorige scherm':'terug',
    'recent':'recente apps','recente apps':'recente apps','appwisselaar':'recente apps',
    'snelpaneel':'snelpaneel','snelle instellingen':'snelpaneel',
    'meldingenpaneel':'meldingenpaneel','toon meldingen':'meldingenpaneel'
}
def find_apps(name=''):
    entries=catalog()
    if not name:return [item for item,_ in entries]
    found=select(name,entries,True)
    if norm(name) in ALIASES:
        package,_=ALIASES[norm(name)]
        found.extend(item for item,_ in entries if item.package==package and item not in found)
    return found

def description(item,items):
    if any(other!=item and norm(other.name)==norm(item.name) for other in items):
        suffix=item.component if sum(t.package==item.package for t in items)>1 else item.package
        return item.name+'  ·  '+suffix
    return item.name

def choose(items):
    pos=0
    while True:
        page=items[pos:pos+7]
        for i,item in enumerate(page,1):print(' ',i,description(item,items))
        options=['nummer']
        if pos+7<len(items):options.append('v verder')
        if pos:options.append('t terug')
        choice=input('  '+', '.join(options)+', 0 stop  ').strip().casefold()
        if choice in ('','0','q','stop'):return None
        if choice=='v' and pos+7<len(items):pos+=7
        elif choice=='t' and pos:pos-=7
        elif choice in ('1','2','3','4','5','6','7') and int(choice)<=len(page):
            return page[int(choice)-1]
        else:print('  Kies een nummer uit de lijst.')

def command(value,interactive=False):
    if not clean(value,100000) or len(value.encode('utf-16-le'))>200000:raise Unavailable('Gebruik maximaal 100.000 tekens zonder verborgen tekens.')
    text=' '.join(value.split())
    if not text or text.casefold() in ('0','stop','q','annuleer','terug naar chat'):return 0
    special=re.sub(r'(?iu)^taak\s+','',value.strip())
    if (len(special.encode('utf-16-le'))>700 or re.search(r'(?iu)\b(?:foto(?:otje)?|afbeelding|plaatje) van\b',special)
            or re.match(r'(?iu)^(?:typ|type|plak|plakken|selecteer|kopieer|kopi[eë]ren|alles selecteren|alles kopi[eë]ren|schrijf|noteer|maak een (?:nieuwe )?notitie)\b',special)
            or re.search(r'(?iu)\ben (?:typ|schrijf|noteer)\b',special)
            or not MOVES.match(special) and re.search(r'(?iu)\b(?:daarna|vervolgens|vergelijk|zoek uit|en dan|en (?:kijk|laat|geef|toon|vertel|wissel|controleer|keer|vat))\b',special)):
        # Hand off via stdin. Never put the entered text in a tmux command.
        return sp.run([str(Path.home()/'.local/bin/ai-live'),'v'],input=special+'\n',text=True).returncode
    nav_name=re.sub('^open (?:het )?','',text.casefold().rstrip('?!.'))
    navigation=NAVIGATION.get(nav_name)
    goal=re.match(r'(?i)^(?:taak |zoek |vind |(?:ga|navigeer) in |(?:open|start) .+? en (?:zoek|vind|ga naar|open|tik op) |(?:veeg|scroll) .*?\btot(?:dat)? )',text)
    if not goal and not spoken(text) and re.match(r'(?i)^(?:ik wil |ik zoek |help me |laat (?:me|mij) |(?:kun|kan|wil) (?:je|jij) )',text):
        goal=True
    if goal or navigation or MOVES.match(text):
        # The Android side still reviews the proposed movements before Start.
        draft='taak '+re.sub('(?i)^taak ','',text) if goal else navigation or text
        code=sp.run([str(Path.home()/'.local/bin/ai-voorstel'),draft]).returncode
        if code:raise Unavailable('Het voorstel kon niet worden klaargezet.')
        return 0
    action,_,rest=text.partition(' ')
    search=action.casefold()=='apps'
    dry=action.casefold()=='controleer'
    if search:
        if rest and not norm(rest):raise Unavailable('Typ een deel van een appnaam.')
        items=find_apps(rest)
        if not items:raise Unavailable('Geen app gevonden met die naam.')
        if not interactive:
            for item in items:print(description(item,items))
            return 0
    else:
        if dry:text=rest
        name=spoken(text) or text
        if not clean(name) or not norm(name) or re.search(r'[;|<>\x60\\/$:=]',name):
            raise Unavailable('Typ een appnaam of bijvoorbeeld open insta.')
        items=select(name)
        if len(items)==1:
            target=items[0]
            if dry:
                print(target.name+'  ·  '+(target.component or target.argv()[3]))
                return 0
            target.open()
            print('Startverzoek verstuurd voor '+target.name+'.',flush=True)
            return 0
        if not items:
            items=find_apps(name)
            if not items:raise Unavailable('Geen starticoon gevonden. Zoek met apps en een deel van de naam.')
            print('Geen exacte naam. Bedoel je een van deze apps?')
        else:print('Er zijn meerdere apps met die naam.')
        if dry or not interactive:
            for item in items[:8]:print(' ',description(item,items))
            return 2
    target=choose(items)
    if target:
        target.open()
        print('Startverzoek verstuurd voor '+target.name+'.',flush=True)
    return 0

def main(args):
    os.umask(0o077)
    if args and args[0].casefold()=='telefoon':args=args[1:]
    task=args==['taak']
    prompt=not args or (len(args)==1 and args[0].casefold() in ('open','start','ga','taak'))
    tty=sys.stdin.isatty() and sys.stdout.isatty()
    if prompt:
        print('\n  \033[1;36m'+('Geef een taak' if task else 'Telefoon bedienen')+'\033[0m\n'
              +('  Zeg in één zin wat je wilt bereiken.\n' if task else '  Typ je doel of een appnaam.\n')+
              '  zoek op YouTube naar origami\n'
              '  vind de knop Help   ·   recente apps\n'
              +('  open Insta   ·   ga naar Menu\n' if task else '  insta   ·   apps   ·   wifi\n')+
              '  Controleer het plan en kies Start.\n'
              '  Enter zonder tekst sluit dit menu.\n')
    while True:
        try:
            value=input('  Opdracht  ') if prompt else ' '.join(args)
            if prompt and not value.strip():return 0
            if task and prompt and value.casefold() not in ('0','q','stop'):
                value='taak '+value
            return command(value,tty)
        except (Unavailable,OSError,sp.SubprocessError) as e:
            print('  '+(str(e) if isinstance(e,Unavailable) else 'Uitvoeren in Termux mislukt ('+type(e).__name__+').'),file=sys.stderr)
            if not prompt or not tty:return 1

if __name__=='__main__':
    try:sys.exit(main(sys.argv[1:]))
    except (KeyboardInterrupt,EOFError):sys.exit(0)
