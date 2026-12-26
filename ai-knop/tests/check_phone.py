"""Read-only fixture tests for local launching, the phone menu and shell routing."""
from pathlib import Path
import contextlib,os,pty,sys,subprocess as sp,tempfile,shutil,io,time,termios,json
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'.local/share/ai'))
import phone as p
for goal in ['typ: Code  A','kopieer alles','plakken','selecteer alles','noteer drie ideeën','vind een foto van een zeearend',
             'Zoek een route en laat de opties zien','Vergelijk Noord en Zuid en ga daarna terug']:
    with patch.object(p.sp,'run',return_value=sp.CompletedProcess([],0)) as run:
        assert p.command(goal)==0
        run.assert_called_once_with([str(Path.home()/'.local/bin/ai-live'),'v'],input=goal+'\n',text=True)
IG='com.instagram.android/.activity.MainTabActivity'
REAL=p.Target('Instagram',IG)
for phrase in ['open insta','open instagram','kan jij even de app insta openen?', 'Start Insta!', 'Ga naar Insta', 'Zou je Insta kunnen openen?', 'open Insta voor me','Wil je de app Insta openen?']:
    assert p.norm(p.spoken(phrase)) in ['insta','instagram'],phrase
for phrase in ['','niet openen','hoe kan ik insta openen?', 'open geen app','Open x en tik op betalen',
               'open x\ny','open x\u202e','open x; sleep 1','open tel:123', 'open https://example.com','open $HOME','Stop','waar zit de knop Zoeken?']:
    assert p.spoken(phrase) is None,phrase
with patch.object(p.sp,'check_output',return_value=IG+'\nnot.a.real/.Two\ninvalid\n'+IG+'\n') as cmd:
    assert p.components(REAL.package)=={REAL.package:{IG}}
    assert cmd.call_args.kwargs['stdin']==sp.DEVNULL
    assert cmd.call_args.args[0][:3]==['/system/bin/cmd','package','query-activities']
    assert p.select('IG')==[REAL] and p.select('instagram')==[REAL]
    with patch.object(p.sp,'run',return_value=sp.CompletedProcess([],0,'Starting:','')) as start:
        assert REAL.open() and not REAL.open(lambda:True)
        assert start.call_count==1 and not start.call_args.kwargs.get('shell')
        assert start.call_args.args[0]==['am','start','-f','0x10200000','--activity-no-animation','-a',p.MAIN,'-c',p.LAUNCHER,'-n',IG]
        assert start.call_args.kwargs['stdin']==sp.DEVNULL
        assert p.select('Wi-Fi')[0].argv()==['am','start','-a','android.settings.WIFI_SETTINGS']
        assert p.select('startscherm')[0].argv()[-1]==p.HOME
with patch.object(p,'components',return_value={}),patch.object(p.sp,'run') as am:
    for target in [REAL,p.Target('bad','one/.x; echo text'),p.Target('bad',panel='file://oops')]:
        try:target.open()
        except p.Unavailable:pass
        else:raise AssertionError(target)
    assert not p.select('insta',[(p.Target('Insta','fake/.Main'),{'insta'})])
    am.assert_not_called()
with patch.object(p,'components',return_value={REAL.package:{IG}}),patch.object(p.sp,'run',return_value=sp.CompletedProcess([],0,'','Error: Permission denial')):
    try:REAL.open()
    except p.Unavailable:pass
    else:raise AssertionError('OS error ignored')
with patch.object(p.sp,'check_output',side_effect=FileNotFoundError('cmd unavailable')):
    try:p.components()
    except p.Unavailable as error:assert 'applijst' in str(error)
    else:raise AssertionError('missing Android package command leaked')
with patch.object(p,'components',return_value={REAL.package:{IG}}),patch.object(p.sp,'run',side_effect=PermissionError('am unavailable')):
    try:REAL.open()
    except p.Unavailable as error:assert 'startverzoek' in str(error)
    else:raise AssertionError('missing Android activity command leaked')
two=[(p.Target('Taken',pkg+'/.Main'),{'taken'}) for pkg in ['first.test','second.test']]
with patch.object(p,'catalog',return_value=two),patch.object(p.Target,'open',autospec=True) as start,contextlib.redirect_stdout(io.StringIO()):
    assert p.command('open taken')==2
    assert p.command('open take')==2
    assert p.command('apps')==0
    assert p.command('controleer first.test')==0
    assert p.command('open first.test')==0
    start.assert_called_once_with(two[0][0]);start.reset_mock()
    with patch('builtins.input',return_value='2'):assert p.command('open taken',True)==0
    start.assert_called_once_with(two[1][0]);start.reset_mock()
    with patch('builtins.input',return_value='0'):assert p.command('open taken',True)==0
    start.assert_not_called()
with patch.object(p.sp,'run',return_value=sp.CompletedProcess([],0)) as run:
    for long in ['zoek '+'s'*411,'zoek '+'森'*99995]:
        assert p.command(long)==0
        assert run.call_args.args[0]==[str(Path.home()/'.local/bin/ai-live'),'v']
        assert run.call_args.kwargs['input']==long+'\n'
    assert p.command('veeg omhoog 2x')==0
    assert run.call_args.args[0]==[str(Path.home()/'.local/bin/ai-voorstel'),'veeg omhoog 2x']
    for typed,proposal in [('zoek op YouTube naar origami','taak zoek op YouTube naar origami'),('taak vind de knop Help','taak vind de knop Help'),('recente apps','recente apps'),('open snelpaneel','snelpaneel')]:
        assert p.command(typed)==0
        assert run.call_args.args[0]==[str(Path.home()/'.local/bin/ai-voorstel'),proposal]
with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,HOME=h):
    f=Path(h)/'app.apk';f.write_bytes(b'1')
    def fake(version):
        return "application-label:'Notities'\napplication-label-nl:'"+version+"'\n"
    with patch.object(p,'components',return_value={'pkg.test':{'pkg.test/.Main'}}),patch.object(p,'sources',return_value={'pkg.test':str(f)}),patch.object(p.sp,'run') as aapt:
        aapt.return_value=sp.CompletedProcess([],1,fake('Mij\u200bn lijst'),'')
        assert p.catalog()[0][0].name=='Mijn lijst'
        assert p.select('mijn LIJST')[0].name=='Mijn lijst'
        assert aapt.call_count==1
        assert (Path(h)/'.cache/ai-knop/namen.json').stat().st_mode & 0o077==0
        stamp=f.stat().st_mtime_ns+10**9;os.utime(f,ns=(stamp,stamp))
        aapt.return_value=sp.CompletedProcess([],0,fake('Anders'),'')
        assert p.catalog()[0][0].name=='Anders' and aapt.call_count==2
        cache=Path(h)/'.cache/ai-knop/namen.json'
        broken=json.loads(cache.read_text())
        broken['pkg.test']['info']['names']=None
        cache.write_text(json.dumps(broken))
        aapt.return_value=sp.CompletedProcess([],0,fake('Hersteld'),'')
        assert p.catalog()[0][0].name=='Hersteld' and aapt.call_count==3
        cache.unlink()
        with patch.object(p.tempfile,'NamedTemporaryFile',side_effect=OSError('disk unavailable')):
            assert p.catalog()[0][0].name=='Hersteld'
        with patch.object(p.Path,'mkdir',side_effect=PermissionError('cache unavailable')):
            assert p.catalog()[0][0].name=='Hersteld'
print('Telefoon • lokale namen, afkortingen, panelen, annulering, twee dezelfde namen, cache en Android-fouten OK')
YOUTUBE=p.Target('YouTube','com.google.android.youtube/.Main')
with patch.object(p,'select',return_value=[YOUTUBE]),patch.object(p,'components',return_value={YOUTUBE.package:{YOUTUBE.component}}),patch.object(p,'cmd',return_value=YOUTUBE.package+'/.Results\n'),patch.object(p.sp,'run',return_value=sp.CompletedProcess([],0,'','')) as am,contextlib.redirect_stdout(io.StringIO()):
    with patch('builtins.input',return_value=''):assert p.direct_search('taak zoek op YouTube naar origami')
    am.assert_not_called()
    with patch('builtins.input',return_value='1'):assert p.direct_search('taak zoek naar origami op YouTube')
    assert am.call_args.args[0]==['am','start','-f','0x10000000','--activity-no-animation','-a',p.SEARCH,'-p',YOUTUBE.package,'--es','query','origami']
    assert am.call_count==1 and not am.call_args.kwargs.get('shell')
    for s in ['--unsafe','https://foo','127.0.0.1:8123','private\nline', 'wallet','12345678','$HOME']:
        try:YOUTUBE.search_args(s)
        except p.Unavailable:pass
        else:raise AssertionError(s)
    with patch.object(p,'cmd',return_value='bad.other/.Search'):
        try:YOUTUBE.search_args("origami")
        except p.Unavailable:pass
        else:raise AssertionError("query routed to other app")
print('Termux • directe zoekopdracht, bevestiging, annulering, pakket en zoekterm OK')
