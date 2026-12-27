"""Replay a multi-screen reading task across a model transport restart.

Optional real Codex quota. Every app, row and screen here is fictional. The
clock covers the planner and local runtime but not Android rendering/gestures.
The grader is outside the agent; no expected value appears in the goal.
"""
import argparse
import json
import random
import re
import time
import uuid

from route_trial import render, live, progress


def example(seed):
    rng = random.Random(seed)
    subject, field, units = rng.choice([
        ('Wandelingen', 'afstand', 'km'), ('Concerten', 'duur', 'minuten'),
        ('Werkplaatsen', 'capaciteit', 'plekken'), ('Excursies', 'reistijd', 'minuten')])
    names = rng.sample(['Strand', 'Ster', 'Meer', 'Licht', 'Klok', 'Heide', 'Tuin',
                        'Brug', 'Roos', 'Plein', 'Toren', 'Wind', 'Duin', 'Veld'], 9)
    values = rng.sample(range(11, 99), 9)
    pages = []
    for pos in range(3):
        title = f'{subject} - {pos+1} van 3'
        group = [(names[k], f'{field.capitalize()} {values[k]} {units}')
                 for k in range(pos*3, pos*3+3)]
        text = [[56, 114, 890, 164, 1, title]]
        for k, (name, value) in enumerate(group):
            y = (231+176*k)*1000//960
            text += [[69, y, 780, y+41, 0, name], [69, y+64, 900, y+104, 0, value]]
        pages.append((title, group, text))
    take = rng.sample([0, 1, 2], 3)
    chosen = [3*i+take[i] for i in range(3)]
    rng.shuffle(chosen)
    labels = [names[i] for i in chosen]
    goal = ('Zoek in Gids bij '+subject.lower()+' de '+field+' van '+', '.join(labels)+
            '. Geef alleen deze drie namen met hun getal in de gevraagde volgorde.')
    expected = [(names[i], values[i]) for i in chosen]
    return goal, pages, names, expected


def grade(path, names, answer, expected):
    if not path or path[-1][1] != 'done' or {p[0] for p in path} != {0, 1, 2}:
        return False
    found = re.findall(r'(?<!\w)(?:'+'|'.join(map(re.escape,names))+r'|\d+)(?!\w)', answer, re.I)
    return [s.casefold() for s in found] == [v for k, n in expected for v in (k.casefold(), str(n))]


def trial(seed, restart=True, text=True, native=False):
    rng = random.Random(seed+1)
    goal, pages, names, expected = example(seed)
    images = [render(title, rows, rng.randrange(4)) for title, rows, _ in pages]
    meta = dict(goal=goal, run=uuid.uuid4().hex, mode='assist', apps=['Gids'],
                current=0, task=True, vision=True, fastView=True, ahead=True)
    timing = None
    if native:
        from readout_trial import pair
        from trial_transport import InstalledSession
        timing = pair(seed, repeats=10)
        excerpts = timing.pop('pages')
        brain = InstalledSession(timing['version'])
    else:
        excerpts = [p[2] for p in pages]
        brain = live.Brain()
        brain.wide_answers = True
    pos = 0
    answer = last = ''
    path = []
    rejoined = 0
    start = time.monotonic()
    try:
        for tick in range(1, 11):
            if restart and pos == 2 and not rejoined:
                brain.reconnect()
                rejoined = tick
            choices = []
            if pos > 0:
                choices.append(dict(type='scroll', label='Omhoog'))
            if pos < 2:
                choices.append(dict(type='scroll', label='Omlaag'))
            rng.shuffle(choices)
            packet = dict(meta, last=last, options=choices, tick=tick)
            if text:
                packet['readout'] = excerpts[pos]
            before = time.monotonic()
            result = brain.step(packet, [images[pos]], lambda: False)
            action = result['action']
            label = choices[result['index']-1]['label'] if action=='choose' else ''
            path.append([pos, action, label, int(1000*(time.monotonic()-before)), result.get('local', False)])
            if action == 'choose':
                pos += 1 if label == 'Omlaag' else -1
                last = progress.receipt('scroll', label, '', 'Gids')
            elif action == 'wait':
                last = 'Wacht op de app'
            else:
                answer = result.get('answer', '')
                break
    finally:
        brain.close()
    return dict(seed=seed, channel='synthetic screens with Codex', native=timing, text=text, restart=restart,
                rejoined=rejoined, goal=goal, expected=expected, answer=answer, path=path,
                verified=grade(path, names, answer, expected) and (not restart or bool(rejoined)),
                model_rounds=sum(1 for p in path if not p[4]),
                actions=sum(p[1]=='choose' for p in path), elapsed_ms=round(1000*(time.monotonic()-start)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', action='store_true', required=True)
    parser.add_argument('--seed', type=int)
    parser.add_argument('--native', action='store_true',
                        help='Use installed Android text pairing and a separate Termux packet session')
    parser.add_argument('--no-restart', action='store_true')
    parser.add_argument('--no-text', action='store_true')
    args = parser.parse_args()
    seed = args.seed if args.seed is not None else random.SystemRandom().getrandbits(32)
    result = trial(seed, not args.no_restart, not args.no_text, args.native)
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(0 if result['verified'] else 1)
