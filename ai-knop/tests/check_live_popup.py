"""Verify text entry and result visibility in short Termux popups."""
import os,pty,runpy,select,shutil,subprocess as sp,tempfile,termios,time
from pathlib import Path

root=Path(__file__).resolve().parents[2]
source=root/'.local/bin/ai-live'
sizes=[(48,13),(29,11),(40,10),(32,7),(27,6),(26,5),(18,4)]
events=['Live • Bediening aan • vensterbeeld beschikbaar',
        'Live • beurt 1 • 709 ms • model','Live • beurt 2 • 1800 ms • model',
        'Live • bijgestuurd • beurt 2',
        'Live • 6762 ms • model 3× • scans 15× 247 ms • beeld 0 ms • antwoorden 4654 ms',
        'Live • omweg-gelukt • stappen 3']
report=runpy.run_path(str(source))['status_report']
env=report.__globals__
now=str(int(time.time()))
for rc,header in [(1,'aiknop-live '+now),(0,'aiknop-live-other '+now),(0,'aiknop-live bad-time'),(0,'')]:
    env['mux']=lambda *args:sp.CompletedProcess(args,rc,stdout=header+'\n'+'\n'.join(events))
    assert env['link_state']()==(None,[])
    assert report((18,4))==['Niet gekoppeld','Kies AI → v']
long_link=['Live • koppeling 8 uur']+events[:1]
restart=events+['Koppeling gesloten.','Live • koppeling 8 uur','AI-knop gekoppeld.','Live • Bediening aan • vensterbeeld beschikbaar']
env['mux']=lambda *args:sp.CompletedProcess(args,0,stdout='aiknop-live '+now+'\n'+'\n'.join(restart))
assert env['link_state']()[1]==restart[-3:]
assert 'Omweg gelukt' not in str(report())
sample=['Live • koppeling 8 uur',events[0],events[1],'AI-knop • stap',events[2],'AI-knop • beeld nodig',
        'Live • beurt 3 • 2021 ms • model','AI-knop • controle klaar',events[4],'Live • klaar • stappen 1']
env['mux']=lambda *args:sp.CompletedProcess(args,0,stdout='aiknop-live '+now+'\n'+'\n'.join(sample))
assert 'Volgens Codex' in str(report()) and '1× stapvoorstel' in str(report()) and '1× beeld' in str(report())
sample[5]='AI-knop • privétekst die niet bewaard mag worden'
assert 'privétekst' not in str(env['link_state']()) and 'Modelkeuzes' not in str(report())
sample.append('Koppeling gesloten.')
assert report((18,4))==['Opnieuw koppelen…']
cases=[[],long_link,events[:1],events[:4],events,events[:4]+['Live • deeldoelen 2/5'],
       events[:4]+['Live • deeldoelen 5/5']+events[4:],
       ['Live • Bediening uit • vensterbeeld uit'],
       ['Live • gestopt • stappen 0'],
       ['Live • 2147483647 ms • model 100001× • scans 450000× 179865007 ms • beeld 60000 ms • antwoorden 1002800700 ms',
        'Live • venster • stappen 100000'],
       ['Live • 40100000 ms • model 0× • scans 200000× 7000000 ms • beeld 0 ms • antwoorden 120000 ms',
        'Live • limiet • stappen 100000'],
       ['Live • 180000 ms • model 18× • scans 257× 12947 ms • beeld 555 ms • antwoorden 146007 ms',
        'Live • kleurproef-gelukt • stappen 12']]
for case in cases:
    env['mux']=lambda *args:sp.CompletedProcess(args,0,stdout='aiknop-live '+now+'\n'+'\n'.join(case))
    for w,h in sizes:
        rows=report((w,h))+['Enter voor chat']
        assert len(rows)<=h and max(map(len,rows))<=w,(w,h,rows)
        if case is long_link:
            assert '8 uur' in str(rows),rows
        if case is events:
            assert 'Omweg gelukt' in rows and '6,76 s' in str(rows) and 'bijgestuurd' in str(rows)
        if case and 'Bediening uit' in case[0]:
            assert 'AI → b' in str(rows)

with tempfile.TemporaryDirectory() as h:
    home=Path(h)
    def script(name,body):
        path=home/name
        path.write_text('#!'+shutil.which('bash')+'\n'+body+'\n')
        path.chmod(0o700)
        return path
    # Never use the real connection, installed apps or Android launcher.
    pm=script('pm','echo queried > "$HOME/pm-called"; exit 1')
    (home/'events').write_text('\n'.join(events)+'\n')
    script('tmux','''[[ "$3" = display-message && "$5" = '=aiknop-live:' &&
        "$9" = capture-pane && "${10}" = -pt && "${11}" = '=aiknop-live:' ]] || exit 1
echo "aiknop-live $(date +%s)"
cat "$HOME/events"''')
    client=home/'ai-live'
    client.write_text(source.read_text().replace('/system/bin/pm',str(pm)))
    client.chmod(0o700)
    for key,prompt in [('status',b'Enter voor chat'),('v',b'Doel  ')]:
        for width,height in sizes:
            m,s=pty.openpty()
            termios.tcsetwinsize(s,(height,width))
            p=sp.Popen([str(client),key],stdin=s,stdout=s,stderr=s,cwd=h,start_new_session=True,
                env=dict(os.environ,HOME=h,PATH=h+':'+os.environ['PATH'],TERM='xterm-256color',AI_KNOP_POPUP='1'))
            try:
                data=b''
                deadline=time.monotonic()+3
                while prompt not in data and p.poll() is None and time.monotonic()<deadline:
                    if select.select([m],[],[],.08)[0]:data+=os.read(m,4096)
                assert prompt in data and data.startswith(b'\033[2J\033[H'),(key,data)
                rows=data.decode().replace('\r','').split('\033[H')[-1].splitlines()
                assert len(rows)<=height and max(map(len,rows))<=width,(width,height,rows)
                if key=='status':
                    assert b'6,76 s' in data and b'Omweg gelukt' in data and b'bijgestuurd' in data.lower()
                else:assert b'Start' in data
                os.write(m,b'\n')
                assert p.wait(timeout=2)==0 and not (home/'pm-called').exists()
            finally:
                if p.poll() is None:p.terminate();p.wait(timeout=2)
                os.close(m);os.close(s)
print(f'Live popup • {len(cases)*len(sizes)} status layouts and {2*len(sizes)} PTYs down to 18×4, no Android queries for status or empty input OK')
