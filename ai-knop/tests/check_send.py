from pathlib import Path
import tempfile, runpy, os, subprocess as sp
from unittest.mock import patch
from urllib.parse import unquote
send=runpy.run_path('../.local/bin/ai-voorstel')['send']
command="tik op Proefknop, swipe omhoog 3x"
with tempfile.TemporaryDirectory() as h:
    paths=[]
    def inspect(argv,**kwargs):
        assert argv[:6]==['am','start','-a','nl.lokaal.aiknop.VOORSTEL','-n','nl.lokaal.aiknop/.Main']
        assert argv[6:-1]==['--grant-read-uri-permission','-d']
        assert argv[-1].startswith('content://com.termux.documents/document/%2F')
        path=Path(unquote(argv[-1].split('/')[-1]))
        assert path.parent==Path(h)/'.local/share/ai'
        assert path.stat().st_mode & 0o077==0
        assert path.read_text().split('\n')[1]==command
        assert command not in str(argv)
        paths.append(path)
    installed='package:nl.lokaal.aiknop versionCode:5'
    with patch('subprocess.check_output',return_value=installed),patch('subprocess.run',side_effect=inspect),patch('time.sleep'):
        for invalid in ['','stop','open camera','tik op \u202eX','tik 1\nswipe omhoog']:
            try:send(Path(h),invalid)
            except ValueError:continue
            raise AssertionError(invalid)
        send(Path(h),command)
    assert len(paths)==1 and not paths[0].exists()
    with patch('subprocess.check_output',return_value=installed),patch('subprocess.run',side_effect=sp.TimeoutExpired('am',1)):
        try:send(Path(h),command)
        except sp.TimeoutExpired:pass
        else:raise AssertionError()
    assert not list(paths[0].parent.iterdir())
    print('Local draft handoff, permission and temporary file cleanup OK')
# The Termux shortcut presents an editable goal and never starts the task.
with tempfile.TemporaryDirectory() as h:
    paths=[]
    command="taak zoek op YouTube naar origami"
    with patch('subprocess.check_output',return_value='package:nl.lokaal.aiknop versionCode:9'),patch('subprocess.run',side_effect=inspect),patch('time.sleep',side_effect=AssertionError("unexpected fixed delay")):
        send(Path(h),command)
        assert len(paths)==1 and not paths[0].exists()
        command="recente apps";send(Path(h),command)
        assert len(paths)==2 and not paths[1].exists()
        command="taak live "+"森"*1200
        v29='package:nl.lokaal.aiknop versionCode:29'
        send(Path(h),command,installed=v29)
        assert len(paths)==3 and not paths[-1].exists()
        for cmd,version in [(command+'X',v29),(command,v29[:-1]+'8'),("taak live "+"🌿"*601,v29)]:
            try:send(Path(h),cmd,installed=version)
            except ValueError:continue
            raise AssertionError('Te lang doel of ongeschikte versie')
        assert len(paths)==3
        command='taak live '+'森'*100000
        send(Path(h),command,installed='package:nl.lokaal.aiknop versionCode:35')
        assert len(paths)==4
        try:send(Path(h),command+'Z',installed='package:nl.lokaal.aiknop versionCode:35')
        except ValueError:pass
        else:raise AssertionError
print('Termux • taak en navigatie, voorstel gelezen en meteen opgeruimd OK')
