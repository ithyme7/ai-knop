"""Replay interrupted reading and tab changes against a local state tracker.

No model calls, gestures, app data or real images. A prior source tree can be
specified for A/B tests. The known answers are hidden from the tracker.
"""
import argparse
import json
from pathlib import Path
import random
import sys
import time


def surface(turn, app, page, words, offset=0):
    rows = [[22, 100+i*100+offset, 900, 159+i*100+offset, int(i==0), text]
            for i, text in enumerate(words)]
    return dict(doel='Vergelijk de beschikbaarheid van de locaties op de lijst.',
                modus='Bedienen', actief=app, gekozen_apps=['Gids', 'Kaart'], beurt=turn,
                beeld=True, vorige_stap='', zichtbaar=[], leesregels=rows,
                opties=[dict(index=1, type='nav', label='Overzicht'),
                        dict(index=2, type='scroll', label='Omlaag'),
                        dict(index=3, type='review', label=f'Tab {turn%5+1}')]), \
        [f'fictional-{turn}-{page}'.encode()]


def trial(n, seed):
    from live_progress import Progress
    from live_objectives import Objectives
    rng = random.Random(seed)
    stats = dict(tasks=n, returned=0, recognized=0, fresh=0, false_returns=0,
                 kept=0, false_transfers=0, overflows=0, observations=0)
    started = time.monotonic_ns()
    for example in range(n):
        facts = Objectives()
        facts.typed = True
        token = f'{rng.randrange(100_000):05d}'
        first = ['Locatie', 'Vrije ruimte', token]
        locations = [['Ruimte', f'Terrein {p+1}', f'Beschikbaar {rng.randrange(100)}']
                     for p in range(rng.randrange(2, 6))]
        path = [first]
        path.extend(locations)
        path.extend(rng.choice(locations) for _ in range(rng.randrange(11, 54)))
        path.extend([['Locatie', 'Vrije ruimte', token+'0'], first])
        state = None
        known = {}
        # Last two screens test source isolation and literal digit precision.
        for turn, words in enumerate(path, 1):
            app = 'Kaart' if turn == len(path) else 'Gids'
            key = app, tuple(words)
            screen, pixels = surface(turn, app, example, words, rng.randrange(10))
            if state is None:
                state = Progress(screen)
            state.observe(screen, pixels)
            delta = state.describe(screen).get('sinds_vorige_stap', {})
            previous = delta.get('zelfde_leesregels_als_beurt')
            if key in known:
                stats['returned'] += 1
                stats['recognized'] += int(previous == known[key])
            else:
                stats['fresh'] += 1
                stats['false_returns'] += int(previous is not None)
            known[key] = turn
            facts.observe(screen)
            stats['observations'] += 1
            if len(facts.excerpts)>8 or len(facts.facts)>32:
                stats['overflows'] += 1
        facts.forget_images()
        ok = dict(resultaat='Vrije ruimte', app='Gids', soort='lezen')
        kept = facts.excerpts.get(1, ())
        stats['kept'] += int(bool(kept) and kept[-1][-1]==token and facts.supports(ok, 1))
        stats['false_transfers'] += int(any(facts.supports(dict(ok, **change), 1)
            for change in (dict(app='Kaart'), dict(soort='openen'), dict(soort='invoeren'),
                           dict(soort='zoeken'))))
    stats['elapsed_ms'] = round((time.monotonic_ns()-started)/1e6, 3)
    return stats


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--tasks', type=int, default=100)
    p.add_argument('--seed', type=int, default=0xE405)
    args = p.parse_args()
    if not 1<=args.tasks<=5000:
        p.error('Choose 1 to 5000 tasks')
    sys.path.insert(0, str(args.source.resolve()/'termux'))
    print(json.dumps(trial(args.tasks, args.seed)))
