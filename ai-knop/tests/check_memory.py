"""Only explicit private memory, atomic persistence and no model context."""
from pathlib import Path
import os
import sys
import tempfile
import struct,zlib
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '.local/share/ai'))
import jarvis_memory as j
import model_link as m

with tempfile.TemporaryDirectory() as root:
    folder = Path(root) / 'data'
    def ask(text, cancel=lambda: False):
        req = j.parse(text)
        assert req is not None
        return j.answer(req, cancel, folder=folder)

    for q in ('Vertel me over geheugen', 'Wat is geheugen?', 'Open mijn geheugen',
              'Typ onthoud naam: waarde', 'Vergelijk 64 geheugens'):
        assert j.parse(q) is None
    for q in ('Onthoud dat ik graag fiets', 'Onthoud ../file: waarde',
              'Onthoud leeg: ', 'Onthoud abc: ' + 'x'*100000, 'Geheugen onbekend'):
        assert ask(q) == j.HELP
    assert not folder.exists()
    assert 'leeg' in ask('Geheugen lijst')
    assert 'bewaard' in ask('Jarvis, onthoud afspraak: 1234567890123456789 🐦')
    assert '1234567890123456789 🐦' in ask('Geheugen lees AFSPRAAK?')
    assert 'afspraak' in ask('Wat heb je onthouden?')
    assert 'bijgewerkt' in ask('Onthoud afspraak: Een nieuwe waarde.')
    assert ask('Geheugen lees afspraak') == 'afspraak: Een nieuwe waarde.'
    path = folder / 'jarvis-memory.json'
    assert path.stat().st_mode & 0o077 == 0
    before = path.read_bytes()
    assert ask('Onthoud test: niet bewaard', cancel=lambda: True) is None
    assert path.read_bytes() == before
    # Stop just before the atomic publish, after the temporary snapshot exists.
    checks = iter((False, False, True))
    assert ask('Onthoud test: niet bewaard', cancel=lambda: next(checks)) is None
    assert path.read_bytes() == before and not list(folder.glob('.jarvis-memory-*'))
    with j.locked(folder):
        assert 'even bezig' in ask('Geheugen lijst')
    assert 'gewist' in ask('Geheugen wis afspraak')
    assert 'Geen opgeslagen' in ask('Geheugen lees afspraak')
    # Corrupted, over-permissive or symlinked state is never repaired by overwriting.
    path.write_text('{"same":"a","same":"b"}')
    assert 'niets overschreven' in ask('Onthoud x: waarde')
    assert path.read_text() == '{"same":"a","same":"b"}'
    path.unlink()
    path.symlink_to(folder / 'elsewhere')
    assert 'niets overschreven' in ask('Onthoud x: waarde')
    assert not (folder / 'elsewhere').exists()
    path.unlink()
    for i in range(64):
        assert 'bewaard' in ask(f'Onthoud feit {i}: tekst')
    assert 'vol' in ask('Onthoud nieuw: tekst')
    assert 'pagina 6/6' in ask('Geheugen lijst 6')
    assert 'bijgewerkt' in ask('Onthoud feit 63: nieuwe tekst')
    assert 'nieuwe tekst' in ask('Geheugen lees feit 63')
    assert 'gewist' in ask('Geheugen wis feit 0')
    assert 'bewaard' in ask('Onthoud nieuw: tekst')

with tempfile.TemporaryDirectory() as root, tempfile.TemporaryFile() as f:
    s = m.Session(f.fileno(), 'c'*32)
    thread = 'a'*32
    def call(kind, **kwargs):
        op = dict(v=1, key=s.key, seq=s.last+1, kind=kind, **kwargs)
        m.write_frame(s.fd, 0, op)
        s.process(op)
        return m.read_frame(s.fd, m.REPLY)
    def chat(text):
        return call('assistant', thread=thread, question=text)
    assert call('link', client=56)['memory']==1
    with patch.object(j.Path, 'home', return_value=Path(root)), \
         patch.object(s, 'inline', side_effect=AssertionError('private memory must never enter model')):
        assert call('memory',question='Onthoud privé: DIT-BLIJFT-LOKAAL')['kind']=='answer'
        result = call('memory',question='Geheugen lees privé')
        assert 'DIT-BLIJFT-LOKAAL' in result['answer'] and s.previous is None
        assert 'Lokaal geheugen' in chat('Onthoud iets fout')['answer']
        assert 'Lokaal geheugen' in call('memory',question='Onbekende vraag')['answer']
        assert call('memory',question='Geheugen lijst',images=[123])['kind']=='error'
        assert call('memory',question='Geheugen lijst',thread=thread)['kind']=='error'
        # Long memory commands use the same checked external body. A
        # malformed or oversized local command is never passed to a model.
        data=('Onthoud lang: '+'🦜'*1000).encode('utf-8')
        packet=struct.pack('>III',s.last+1,len(data),0)+data
        os.pwrite(s.fd,packet,m.brief.OFFSET)
        assert call('memory',question='',body=[len(packet),zlib.crc32(packet)])['answer']==j.HELP
        assert call('memory',question='',body=[len(packet),zlib.crc32(packet)^1])['kind']=='error'
        assert s.previous is None
        with patch.object(m,'ask',side_effect=AssertionError('memory cannot be sent with an attachment')):
            result=call('ask',question='Geheugen lees privé',images=[123],labels=[],follow=False)
            assert result['kind']=='answer' and 'zonder bijlagen' in result['answer']
            result=call('ask',question='Geheugen lees privé',images=[],labels=['Menu'],follow=False)
            assert result['kind']=='answer' and 'zonder bijlagen' in result['answer']
    with patch.object(s, 'inline', return_value=dict(answer='Model', rows=0, font=17)) as model:
        chat('Wat bedoel je?')
        assert model.call_args.args[2] == []
    s.writer.close()
print('OK | explicit persistent memory, 64 facts, atomic STOP, permissions, lock and no model history')
# The same local assistant is usable in Termux without an Android connection
# or installed model. A failed parse must not start a shell/model session.
import subprocess
with tempfile.TemporaryDirectory() as h:
    cli = Path(__file__).resolve().parents[2] / '.local/bin/ai'
    env = dict(os.environ, HOME=h)
    # Use staging's actual Python modules, but an empty private memory directory.
    lib = Path(h) / '.local/share'
    lib.mkdir(parents=True)
    # Copy only source modules; never use shared memory from the staged home.
    import shutil
    (lib/'ai').mkdir()
    for module in ('jarvis_local.py','jarvis_math.py','jarvis_device.py','jarvis_memory.py'):
        shutil.copyfile(Path(__file__).resolve().parents[2]/'.local/share/ai'/module, lib/'ai'/module)
    def cli_call(*args):
        return subprocess.run(['bash', str(cli), 'jarvis', *args], env=env, text=True, capture_output=True, timeout=5)
    assert 'De uitkomst is 42.' in cli_call('bereken','6 * 7').stdout
    assert 'bewaard' in cli_call('onthoud','test:','CLI gegevens').stdout
    assert 'CLI gegevens' in cli_call('geheugen','lees','test').stdout
    unsupported=cli_call('open', 'mail')
    assert unsupported.returncode == 2 and 'Geen lokale' in unsupported.stderr
print('OK | standalone CLI, no model fallback and private memory in the selected home')
