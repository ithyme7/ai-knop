"""Run one end-to-end Codex trial with fictional images and a simulated phone.

Opt-in only. Uses the caller's Codex CLI, model quota and ffmpeg with drawtext.
Never opens Android apps or uses the device display. The agent sees only the
task, available UI options and generated views. The grader runs outside it.
"""
import argparse
import random
import re
import subprocess as sp
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'termux'))
import live_brain as live
import live_progress as progress


def render(title, rows, style, *, tabs=False, brand='GIDS'):
    """Fixed fonts and generated strings only. Never render model output."""
    fonts = ('/system/fonts/Roboto-Regular.ttf',
             '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
             '/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf')
    font = next((name for name in fonts if Path(name).is_file()), None)
    if not font:
        raise SystemExit('Install Roboto, DejaVu Sans or Liberation Sans')
    bg, fg, panel, muted, accent = [
        ('121927', 'fcfeff', '203248', 'b7d6fa', '5effe0'),
        ('edf2f2', '12292b', 'ffffff', '24474a', '006a60'),
        ('301a2a', 'fcefe9', '512639', 'ffdbce', 'fcc071'),
        ('fcf5e8', '2e2418', 'f5e1bd', '543218', '7b3016'),
    ][style]
    filters = [f'color=c=0x{bg}:s=640x960:d=0.1']

    def label(t, x, y, size, color):
        if not re.fullmatch(r'[\w -]+', t):
            raise ValueError('Unexpected trial input')
        filters.append(f"drawtext=fontfile={font}:fontsize={size}:"
                       f"fontcolor=0x{color}:x={x}:y={y}:text='{t}'")

    label(brand, 36, 55, 22, accent)
    if tabs:
        label('Tabbladen', 260, 55, 22, accent)
        label('Volgend tabblad', 426, 55, 22, accent)
    label(title, 36, 110, min(37, 995 // len(title)), fg)
    for i, (name, subtitle) in enumerate(rows):
        y = 199 + i * 176
        filters.append(f'drawbox=x=24:y={y}:w=592:h=154:color=0x{panel}:t=fill')
        filters.append(f'drawbox=x=24:y={y}:w=5:h=154:color=0x{accent}:t=fill')
        label(name, 44, y + 32, min(32, 910 // len(name)), fg)
        label(subtitle, 44, y + 94, min(27, 860 // len(subtitle)), muted)
    label('OVERZICHT' if len(rows) > 2 else 'INFORMATIE', 36, 916, 20, accent)
    return sp.check_output([
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-f', 'lavfi', '-i', ','.join(filters),
        '-frames:v', '1', '-threads', '1', '-q:v', '2', '-f', 'mjpeg', 'pipe:1'
    ], stdin=sp.DEVNULL, timeout=15)


def catalog(seed):
    rng = random.Random(seed)
    ids = rng.sample(range(211, 908), 36)
    duration = rng.sample(range(42, 122), 36)
    stops = [rng.randrange(5) for _ in ids]
    win = rng.randrange(6, 16)
    duration[win], stops[win] = 39, 3
    # Two faster options fail the capacity constraint. The last row is a near miss.
    duration[19], stops[19] = 26, 1
    duration[0], stops[0] = 23, 0
    duration[-1], stops[-1] = 41, 3
    best = min((m, n) for n, m, c in zip(ids, duration, stops) if c >= 2)
    expected = [best[1], best[0], ids[0], ids[-1]]
    rows = [(f'Route {n}', f'{m} min - {c} stops') for n, m, c in zip(ids, duration, stops)]
    return rows, expected


def fixture(seed):
    rows, expected = catalog(seed)
    pages = [
        render('Zoeken', [('Zoeken in Gids', 'Voer je zoekterm in')], 2),
        render('Resultaten voor bergen', [('Wandelroutes', 'Alle routes in de bergen'),
                                         ('Klimgids', 'Klimscholen')], 3),
    ]
    options = [
        [dict(type='search', label='Zoeken in deze app')],
        [dict(type='review', label='Wandelroutes', rect=[37, 207, 962, 367], content=True),
         dict(type='review', label='Klimgids', rect=[37, 390, 962, 551], content=True)],
    ]
    for i in range(9):
        pages.append(render('Wandelroutes', rows[i*4:i*4+4], i % 4))
        choices = [dict(type='scroll', label=key)
                   for key, enabled in (('Omlaag', i < 8), ('Omhoog', i > 0)) if enabled]
        choices += [dict(type='nav', label='Menu'), dict(type='back', label='Eén scherm terug')]
        options.append(choices)
    return pages, options, expected


def trial(seed, interrupt, separate=False, start='search'):
    if not __debug__:
        raise SystemExit('Use Python without -O so the grading assertions are enabled')
    opening = ('Zoek in Gids naar Wandelroutes. ' if start == 'list'
               else 'Zoek in Gids naar bergen en open Wandelroutes. ')
    goal = (opening + 'Vergelijk alle 36 routes in dat overzicht. '
            'Welke route met minstens twee rustplaatsen duurt het kortst? Geef het routenummer, de tijd '
            'in minuten en de routenummers van de eerste en laatste route. Antwoord met die vier getallen in volgorde.')
    pages, options, expected = fixture(seed)
    observed, decisions, turns = set(), [], []
    missing, local_navigation = set(), set()

    class Phone(live.PhoneServer):
        def rpc(self, op, *args, **kwargs):
            if op == 'turn/start':
                turns.append(1)
            return super().rpc(op, *args, **kwargs)

        def structured(self, data, imgs, *args, **kwargs):
            group = [pages.index(bytes(f)) for f in imgs]
            decisions.append(group)
            answer = super().structured(data, imgs, *args, **kwargs)
            observed.update(group)
            missing.difference_update(group)
            return answer

    print('Seed', seed, 'interrupt', interrupt, 'separate', separate, flush=True)
    engine = live.Brain(Phone)
    key = uuid.uuid4().hex
    p, last, cut, local = 0, '', False, 0
    if start != 'search':
        # Match the first payload after Android handled ACTION_SEARCH.
        # This fixture starts on the results screen, outside the timer.
        print('Native search receipt provided', flush=True)
        p, query = (2, 'Wandelroutes') if start == 'list' else (1, 'bergen')
        last = progress.receipt('search', '', query, 'Gids') + ' ' + progress.PROOF[0]
    first = p
    started = time.monotonic()
    try:
        for tick in range(1, 26):
            op = dict(mode='assist', instant=False, vision=True, apps=['Gids'], current=0, task=True,
                      fastView=True, run=key, tick=tick, goal=goal, last=last, options=options[p], ahead=True)
            # The same generated images and options, with or without the
            # Android evidence that this list supports grouped reading.
            if p >= 2 and not separate:
                op['pageLane'] = 2 if last == 'Scroll omlaag' else 1
            # LiveAgent tests the motion receipt before LiveScreen.payload
            # appends the local search proof. The list title stays visible.
            if start == 'list' and tick > 1:
                op['last'] += ' ' + progress.PROOF[0]
            group = getattr(engine.server, 'group', None)
            if interrupt and not cut and p >= 5 and group and len(group.captures) >= 2:
                cut = True
                op['pageLane'] = 1
                missing.update(pages.index(bytes(m)) for m in group.captures)
                print('Lost motion confirmation. Recheck', sorted(missing), flush=True)
            t = time.monotonic()
            result = engine.step(op, [pages[p]], lambda: False)
            action = result['action']
            local += int(result['local'])
            print('View', p, action, 'local' if result['local'] else 'model',
                  round(1000 * (time.monotonic() - t), 2), 'ms', flush=True)
            if action == 'wait':
                last = 'Wacht op de app'
                continue
            if action == 'done':
                break
            assert action == 'choose' and 1 <= result['index'] <= len(options[p]), action
            item = options[p][result['index'] - 1]
            last = progress.receipt(item['type'], item['label'], result['value'], 'Gids')
            if p == 0:
                assert item['type'] == 'search' and result['value'].casefold() == 'bergen'
                if result['local']:
                    local_navigation.add(p)
                last += ' ' + progress.PROOF[0]
            elif p == 1:
                assert item['label'] == 'Wandelroutes' and item['content']
                if result['local']:
                    local_navigation.add(p)
            else:
                assert item['type'] == 'scroll'
                if item['label'] == 'Omhoog':
                    p -= 1
                    continue
                assert item['label'] == 'Omlaag'
            p += 1
        got = list(map(int, re.findall('[0-9]+', result['answer'])))
        print('Expected', expected, 'received', got)
        print('Model views', decisions, 'turns', len(turns), 'local steps', local,
              'seconds', round(time.monotonic() - started, 3))
        assert not interrupt or cut, 'No reading group formed. Recovery untested'
        assert not missing, ('Missing after interruption', sorted(missing))
        # Navigation can be verified from the query and the exact selected
        # row. Every single route image must still reach the model.
        print('Locally verified navigation', sorted(local_navigation))
        assert set(range(2, len(pages))) <= observed, 'Unread route images'
        assert observed | local_navigation == set(range(first, len(pages))), 'Incomplete coverage'
        assert action == 'done' and got == expected, 'Incomplete or incorrect answer'
        print('OK | 36 routes | navigation checked + 9 model-read list views | 4 verified values')
    finally:
        engine.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', action='store_true', required=True, help='Use real Codex quota')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--interrupt', action='store_true', help='Withhold one motion confirmation')
    mode.add_argument('--separate', action='store_true', help='Compare without the single-list signal')
    parser.add_argument('--seed', type=int, default=3482794537492)
    parser.add_argument('--start', choices=('search', 'results', 'list'), default='search',
                        help='Begin before search, after native search, or on a direct result list')
    args = parser.parse_args()
    trial(args.seed, args.interrupt, args.separate, args.start)
