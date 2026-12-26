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
         patch.object(j, 'datetime', wraps=datetime) as _:
        for i in range(5):
            result = chat('Hoe laat is het?', kind='chat' if i % 2 else 'assistant')
            assert result['kind'] == 'answer' and 'lokale klok' in result['answer']
            assert len(s.previous['turns']) == min(i + 1, 3)
        assert chat('Hoi', b)['kind'] == 'answer'
        assert len(s.previous['turns']) == 1 and s.previous['inline'] == b
    observed = []
    def remote(req, cancel, turns, imgs):
        observed.append((req['vraag'], turns[:]))
        return dict(answer='Modelantwoord', rows=0, font=17)
    with patch.object(s, 'inline', side_effect=remote):
        chat('Wat bedoel je?', b)
        assert observed[0][1][0]['vraag'] == 'Hoi'
        chat('Hoe laat is het in Tokio?', a)
        assert observed[-1] == ('Hoe laat is het in Tokio?', [])
        long = 'Leg uit: ' + '7' * 3000
        # The real long-body path is covered by check_long_input.
        assert j.answer(long) is None
    request('stop')
    assert s.previous is None
    with patch.object(s, 'cancelled', return_value=True):
        assert chat('Hoe laat is het?')['kind'] != 'answer'
    assert s.previous is None
    s.writer.close()

print('OK | fresh local clock, date rollover, no model, original requests, thread isolation and STOP')
