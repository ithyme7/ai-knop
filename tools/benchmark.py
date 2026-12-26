"""Local benchmark run by tools/check.py --benchmark, inside its disposable HOME.

100 seeded replays of a three-app itinerary. Opposing choices change order.
Each app change, label, final marker and returned run/tick is checked against
the generated sequence. Only simulation and local IPC, no real model or UI.
"""
import contextlib
import json
import math
import os
import random
import statistics
import sys
import tempfile
import time
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / 'termux'
sys.path.insert(0, str(LIB))

import live_trace
import model_link as link

APPS = ['Leeszaal', 'Atlas', 'Podiumgids']
MENUS = ('Menu', 'Overzicht', 'Bibliotheek', 'Collecties', 'Ontdekken', 'Verkennen',
         'Informatie', 'Details', 'Weergave', 'Tabbladen', 'Vandaag', 'Week', 'Maand',
         'Kaart', 'Bekijk alles', 'Geschiedenis', 'Lijst', 'Raster', 'Zoekresultaten', 'Afbeeldingen')
GOAL = ''.join('Open ' + app + ', ' + ''.join('kies ' + label + ', ' for label in MENUS)
               for app in APPS) + 'stop zodra je de knop Thema ziet.'
REPEATS = 100


class Offline:
    def ask(self, *args, **kwargs):
        raise AssertionError('The local path unexpectedly requested a model')

    def close(self):
        pass


def examples(rng):
    # The input and expected actions are independent of the planner and parser.
    last = ''
    for section, app in enumerate(APPS):
        for label in MENUS:
            opts = [dict(type='nav', label=label), dict(type='nav', label='Help')]
            # Future destinations are visible early. The explicit stop marker only
            # appears on the final screen, never among these distractors.
            if label in ('Bibliotheek', 'Week'):
                opts.append(dict(type='nav', label='Afbeeldingen'))
            opts += [dict(type='app', label=a) for a in APPS if a != app]
            rng.shuffle(opts)
            yield section, last, opts, ('nav', label)
            last = f'Tik op ‘{label}’'
        opts = [dict(type='app', label=a) for a in APPS if a != app]
        if section < len(APPS) - 1:
            opts.append(dict(type='nav', label='Startpagina'))
            rng.shuffle(opts)
            yield section, last, opts, ('app', APPS[section + 1])
            last = 'App geopend via het gekozen starticoon.'
        else:
            opts.append(dict(type='nav', label='Thema'))
            rng.shuffle(opts)
            yield section, last, opts, None


def distribution(ms):
    ordered = sorted(ms)
    return dict(count=len(ms), mean=round(statistics.mean(ms), 3),
                median=round(statistics.median(ms), 3),
                p95=round(ordered[math.ceil(0.95 * len(ms)) - 1], 3),
                maximum=round(ordered[-1], 3))


def benchmark():
    if not __debug__:
        raise SystemExit('Run without -O so test assertions are active')
    rng = random.Random(940100)
    decisions, routes = [], []
    with tempfile.TemporaryFile() as temp, tempfile.TemporaryDirectory() as history:
        session = link.Session(temp.fileno(), 'c' * 32)
        session.brain = link.live_brain.Brain(Offline)
        session.trace = live_trace.Trace(history)

        def exchange(**payload):
            packet = dict(v=1, key=session.key, seq=session.last + 1, **payload)
            link.write_frame(session.fd, 0, packet)
            session.process(session.incoming())
            return link.read_frame(session.fd, link.REPLY)

        with open(os.devnull, 'w') as quiet, contextlib.redirect_stdout(quiet):
            assert exchange(kind='link', client=54, controls=True, capture=False)['kind'] == 'ready'
            for i in range(REPEATS):
                run = f'{i+1:032x}'
                rows = list(examples(rng))
                assert len(rows) == 63 and rows[-1][-1] is None
                duration = 0
                for tick, (section, last, opts, expected) in enumerate(rows, 1):
                    trail = [[0, 0, 1]] if tick == 1 else []
                    trail.append([tick * 100, section, 43])
                    request = dict(kind='step', run=run, tick=tick, goal=GOAL, mode='assist', last=last,
                                   current=section, apps=APPS, options=opts, images=[], instant=True,
                                   task=True, vision=False, trail=trail)
                    start = time.perf_counter_ns()
                    result = exchange(**request)
                    elapsed = time.perf_counter_ns() - start
                    decisions.append(elapsed / 1e6)
                    duration += elapsed
                    assert result['kind'] == 'decision' and result['local'] is True
                    assert result['run'] == run and result['tick'] == tick and result['value'] == ''
                    if expected is None:
                        assert result['action'] == 'done' and result['index'] == 0
                        assert 'Thema' in result['answer'] and APPS[-1] in result['answer']
                    else:
                        assert result['action'] == 'choose' and 1 <= result['index'] <= len(opts)
                        target = opts[result['index'] - 1]
                        assert (target['type'], target['label']) == expected
                routes.append(duration / 1e6)
                assert exchange(kind='stop', report='klaar', count=62, trail=[[6400, 2, 39]])['kind'] == 'ready'
                assert session.brain.active is None and session.trace is not None
            enabled, records = session.trace.store.recent()
            assert enabled and records
            last = records[0]
            assert (last['tick'], last['steps'], last['local'], last['model'], last['gaps']) == (63, 62, 63, 0, 0)
    assert len(decisions) == REPEATS * 63
    return dict(replays=REPEATS, actions=REPEATS * 62, final_checks=REPEATS, model_calls=0,
                decision_ms=distribution(decisions), route_ms=distribution(routes))


if __name__ == '__main__':
    print(json.dumps(benchmark(), sort_keys=True))
