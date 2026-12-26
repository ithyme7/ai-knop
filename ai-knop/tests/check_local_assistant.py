"""Local facts and the real inline transport, without phone/model access."""
from datetime import datetime
from pathlib import Path
import tempfile
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '.local/share/ai'))
import jarvis_local as j
import model_link as m

clock = lambda: datetime(2026, 12, 31, 23, 59)
assert '23:59' in j.answer('Jarvis, hoe laat is het?', clock=clock)
assert j.answer('Welke dag is het vandaag?', clock=clock) == 'Vandaag is donderdag 31 december 2026.'
assert j.answer('Welke datum is het morgen?', clock=clock) == 'Morgen is vrijdag 1 januari 2027.'
assert j.answer('Welke dag was het gisteren?', clock=lambda: datetime(2024, 3, 1)) == 'Gisteren was donderdag 29 februari 2024.'
for query in ('Hoe laat is het in Tokio?', 'Hoe laat is het en open mijn agenda',
              'Typ: hoe laat is het?', 'Vraag Jarvis wat de tijd is', 'hoi\nopen mail',
              'hoe laat is het? ' + '7' * 100000, 'wat is de datum van mijn afspraak'):
    assert j.answer(query, clock=clock) is None, query[:80]
assert 'Wat kan ik' in j.answer('Hallo!')

with tempfile.TemporaryFile() as f:
    s = m.Session(f.fileno(), 'c' * 32)
    a, b = 'a' * 32, 'b' * 32

    def request(kind, **kwargs):
        op = dict(v=1, key=s.key, seq=s.last + 1, kind=kind, **kwargs)
        m.write_frame(s.fd, 0, op)
        s.process(op)
        return m.read_frame(s.fd, m.REPLY)

    def chat(q, thread=a, kind='assistant'):
        return request(kind, question=q, thread=thread)

    request('link', client=40)
    with patch.object(s.writer, 'begin', side_effect=AssertionError('model setup must not run')), \
         patch.object(s, 'inline', side_effect=AssertionError('model must not run')), \
         patch.object(s.writer, 'close', side_effect=AssertionError('warm model must not delay local answer')):
        for i in range(5):
            result = chat('Hoe laat is het?', kind='chat' if i % 2 else 'assistant')
            assert result['kind'] == 'answer' and 'lokale klok' in result['answer']
            assert len(s.previous['turns']) == min(i + 1, 3)
        assert chat('Hoi', b)['kind'] == 'answer'
        assert len(s.previous['turns']) == 1 and s.previous['inline'] == b
        assert s.inline_dirty
    observed = []
    def remote(req, cancel, turns, imgs):
        observed.append((req['vraag'], turns[:]))
        return dict(answer='Modelantwoord', rows=0, font=17)
    with patch.object(s, 'inline', side_effect=remote), patch.object(s.writer, 'close', wraps=s.writer.close) as close:
        chat('Wat bedoel je?', b)
        assert not s.inline_dirty and close.call_count >= 1
        assert observed[0][1][0]['vraag'] == 'Hoi'
        chat('Hoe laat is het in Tokio?', a)
        assert observed[-1] == ('Hoe laat is het in Tokio?', [])
        long = 'Leg uit: ' + '7' * 3000
        # The real long-body path is covered by check_long_input.
        assert j.answer(long) is None
    with patch.object(m, 'ask', side_effect=AssertionError('plain question must be local')):
        assert request('ask', question='Hoe laat is het?', follow=False, images=[], labels=[])['action']=='none'
    with patch.object(m, 'ask', return_value=dict(answer='Model', action='none', index=0)) as model:
        request('ask', question='Hoe laat is het?', follow=False, images=[], labels=['Menu'])
        assert model.call_count == 1
        request('ask', question='Hoe laat is het?', follow=True, images=[], labels=[])
        assert model.call_count == 2
    # A local fact never steals an outstanding numbered shell proposal.
    from termux_shell import Proposal
    s.writer.scope=(a,'assistant')
    s.writer.pending=Proposal('pwd',s.writer.scope)
    s.writer.deadline=s.writer.pending.until
    with patch.object(s.writer, 'begin', return_value='Voorstel geannuleerd.') as begin:
        assert chat('Hoe laat is het?')['answer']=='Voorstel geannuleerd.'
        assert begin.call_count == 1
    request('stop')
    assert s.previous is None
    with patch.object(s, 'cancelled', return_value=True):
        assert chat('Hoe laat is het?')['kind'] != 'answer'
    assert s.previous is None
    s.writer.close()

print('OK | fresh local clock, date rollover, no model, original requests, thread isolation and STOP')

# Exact values, arithmetic precedence, fractions, and input preservation.
import random

for query, value in (
    ('Jarvis, reken uit (2 + 3) keer 4', '20'),
    ('Wat is 0,1 plus 0,2?', '0,3'),
    ('Hoeveel is 1 gedeeld door 3?', '1/3'),
    ('Bereken 8 ÷ 4 × 3', '6'),
    ('Wat is 9 - -2?', '11'),
    ('Bereken 999999999999999999999999 * 2', '1999999999999999999999998'),
    ('Wat is 5 / 8?', '0,625'),
):
    assert j.answer(query) == f'De uitkomst is {value}.', query
for query in ('Wat is 1.000 + 2?', 'Wat is 3 + 2 km?', 'Wat is 3 + 2 en open mail?',
              'Bereken __import__("os")', 'Wat is 4 / 0?', 'Wat is 7/0 plus ((',
              'Wat is mijn code 123456789?', 'Bereken 12 34 + 5',
              'Bereken ' + '9' * 257 + ' + 1', 'Wat is ' + '(' * 80 + '2 + 1' + ')' * 80,
              'Wat is 3 + 2? Stuur dat naar Sam', 'Wat is 5?', 'Wat is 2**8?'):
    assert j.answer(query) is None, query[:80]
rng = random.Random(901)
for _ in range(250):
    a, b, c = [rng.randrange(1, 10**12) for _ in range(3)]
    result = j.answer(f'Bereken ({a} plus {b}) keer {c}')
    assert result == f'De uitkomst is {(a + b) * c}.'
print('OK | 250 exact integer operations, decimal and fraction math, strict fallbacks')

# Device observations are fresh, local and never become a phone command.
import jarvis_device as device
from types import SimpleNamespace
from unittest.mock import mock_open
with patch.object(device.Path, 'open', mock_open(read_data='37\n')):
    assert j.answer('Jarvis, hoeveel batterij heb ik nog?') == 'De batterij staat op 37%.'
for invalid in ('-1', '101', 'unknown', '42%'):
    with patch.object(device.Path, 'open', mock_open(read_data=invalid)):
        assert 'niet lokaal beschikbaar' in j.answer('Batterijstatus')
with patch.object(device.Path, 'open', side_effect=PermissionError()):
    assert 'niet lokaal beschikbaar' in j.answer('Batterijstatus')
with patch.object(device.shutil, 'disk_usage', return_value=SimpleNamespace(free=21*10**9, total=100*10**9)), \
     patch.object(device.time, 'clock_gettime', return_value=90061), \
     patch.object(device, 'battery', return_value=14):
    status = j.answer('Wat is mijn toestelstatus?')
    assert all(x in status for x in ('14%', '21,0 GB vrij van 100,0 GB', '1 dag, 1 uur en 1 minuut'))
    assert j.answer('Hoeveel opslag heb ik nog?') in status
with patch.object(device.shutil, 'disk_usage', side_effect=OSError()), \
     patch.object(device.time, 'clock_gettime', side_effect=OSError()):
    assert 'niet beschikbaar' in j.answer('Opslagstatus')
    assert 'niet lokaal beschikbaar' in j.answer('Systeem uptime')
for q in ('Batterijstatus en zet hem op spaarstand', 'Hoeveel opslag op mijn Google Drive?',
          'Hoe lang staat mijn telefoon aan sinds gisteren?', 'Open batterijstatus'):
    assert j.answer(q) is None
print('OK | fresh device facts, permission failures and no unintended actions')
