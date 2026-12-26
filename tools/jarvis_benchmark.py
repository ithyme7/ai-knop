"""Measure local Jarvis turns through the actual temporary file transport.

No Android capture, voice recognition, external process or model is measured.
The 500 questions are deterministic and all responses are independently checked.
"""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'termux'))
import model_link as m
from benchmark import distribution


def benchmark():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    times = []
    with tempfile.TemporaryFile() as f, contextlib.redirect_stdout(io.StringIO()):
        session = m.Session(f.fileno(), 'c' * 32)
        def request(kind, **kwargs):
            message = dict(v=1, key=session.key, seq=session.last + 1, kind=kind, **kwargs)
            m.write_frame(session.fd, 0, message)
            session.process(message)
            r = m.read_frame(session.fd, m.REPLY, session.client >= 31)
            assert r['seq'] == message['seq']
            return r
        request('link', client=56)
        try:
            with patch.object(session.writer, 'begin', side_effect=AssertionError('unexpected model setup')), \
                 patch.object(session, 'inline', side_effect=AssertionError('unexpected model call')):
                for n in range(500):
                    if n % 2:
                        question = f'Reken uit ({n} + 7) keer 1234567890123456789'
                        expected = str((n + 7) * 1234567890123456789)
                    else:
                        question, expected = 'Hoe laat is het?', 'lokale klok'
                    started = time.perf_counter_ns()
                    r = request('assistant', question=question, thread='a' * 32)
                    times.append((time.perf_counter_ns() - started) / 1e6)
                    assert r['kind'] == 'answer' and expected in r['answer']
        finally:
            session.writer.close()
    return dict(local_questions=len(times), model_calls=0, reply_ms=distribution(times))


if __name__ == '__main__':
    print(json.dumps(benchmark(), sort_keys=True))
