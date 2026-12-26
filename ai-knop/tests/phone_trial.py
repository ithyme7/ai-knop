"""Explicit hardware benchmark, our non-exported navigation exercise only.
Never operates any external app. Does not end a pre-existing connection."""
import os,time,subprocess as sp,sys,re
from pathlib import Path
mux=['tmux','-S',str(Path.home()/'.local/share/ai/session.sock')]
def active():
 return sp.run(mux+['has-session','-t','=aiknop-live'],capture_output=True).returncode==0
if sys.argv[1:] not in (['--start'],['--start','--fast'],['--start','--chain'],['--start','--detour']):sys.exit('Start zelf met --start. De telefoon opent de proef zonder beeld.')
if active():sys.exit('Er is al een actieve koppeling. Sluit deze vanuit de app voordat je de proef start.')
t=time.monotonic()
detour='--detour' in sys.argv
chain='--chain' in sys.argv
sp.run([str(Path.home()/'.local/bin/ai'),'ketenproef' if chain else 'omwegproef' if detour else 'snelproef' if '--fast' in sys.argv else 'proeflive'],check=True,stdin=sp.DEVNULL)
seen=set();decision_times=[];stamp=None;last=None
while time.monotonic()<t+50 and active():
 msg=sp.run(mux+['capture-pane','-pt','=aiknop-live:','-S','-100','-J'],capture_output=True,text=True,check=True)
 for s in msg.stdout.splitlines():
    if s in seen:continue
    seen.add(s)
    ms=round((time.monotonic()-t)*1000)
    if s.startswith('Live • Bediening'):stamp=ms;continue
    a=re.fullmatch(r'Live • beurt (\d+) • (\d+) ms(?: • (model|lokaal))?',s)
    if a:
        d=int(a[2]);decision_times.append(d)
        print('Timing',int(a[1]),a[3],d,'ms',('gap '+str(ms-last-d)+' ms') if last else '',flush=True)
        last=ms
    if re.fullmatch(r'Live • [0-9]+ ms • model [0-9]+× • scans [0-9]+× [0-9]+ ms • beeld [0-9]+ ms • antwoorden [0-9]+ ms',s):print(s,flush=True)
    if re.fullmatch(r'Live • bijgestuurd • beurt \d+',s):print(s,flush=True)
    if re.fullmatch(r'Live • tijden \d+(?:,\d+){11}',s):print(s,flush=True)
    if s==('Live • keten-gelukt • stappen 24' if chain else 'Live • omweg-gelukt • stappen 3' if detour else 'Live • proef-gelukt • stappen 2'):
        print(s,'decisions',sum(decision_times),'ms','since link',ms-stamp if stamp else -1,'ms total',ms,'ms')
        sys.exit(0)
    if s.startswith(('Live • proef-gestopt','Live • pauze','Live • gestopt','Live • verlopen')):sys.exit('Proef onderbroken')
 time.sleep(.075)
sys.exit('Geen resultaat binnen de meetperiode.')
