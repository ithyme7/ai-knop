"""Model trials with generated images and simulated apps. No device input or browsing.

python -B tools/answer_trials.py --model --seed 321
"""
import argparse
import json
import random
import time
import uuid

from browser_choices_trial import TrialServer, live, progress, render


def examples(rng):
    shows = rng.sample(['Windkracht', 'Sneeuwpop', 'Strandwandeling', 'Bladgroen',
                        'Nachtvlinder', 'Weerlicht', 'Klankkast'], 4)
    colors = rng.sample(['Koraal', 'Amber', 'Mosterd', 'Zilver', 'Goud', 'Oker', 'Indigo'], 4)
    ids = rng.sample(range(1, 999), 4)
    rows = [(title, f'Vak {n:04d}') for title, n in zip(shows, ids)]
    i = rng.randrange(4)
    yield ('labels', f'Lees in de catalogus het vaknummer van {shows[i]}. Antwoord met precies '
           'de vier cijfers inclusief voorloopnullen.', [('Catalogus', rows, 1)], f'{ids[i]:04d}', 'empty')

    floors = rng.sample(range(1, 10), 4)
    i = rng.randrange(4)
    program = [(name, 'Zaal '+color) for name, color in zip(shows, colors)]
    rooms = rng.sample([(color, 'Etage '+str(n)) for color, n in zip(colors, floors)], 4)
    yield ('join', f'Bekijk in Programma in welke zaal {shows[i]} plaatsvindt. Ga daarna naar Zalen en '
           'bepaal op welke verdieping deze zaal ligt. Antwoord uitsluitend met de zaalnaam zonder het '
           'woord Zaal, gevolgd door een koppelteken en het cijfer van de etage, zonder spaties.',
           [('Programma', program, 2), ('Zalen', rooms, 3)], f'{colors[i]}-{floors[i]}', 'format')

    paragraph = ' '.join(f'Op dag {n+1} wordt de route van {show} langs het station en het stadspark '
                         'gecontroleerd door de groep.' for n, show in enumerate(shows*2))
    names = rng.sample(['Dorp', 'Velden', 'Dijk', 'Kust', 'Dennen', 'Weide', 'Brug'], 4)
    i = rng.randrange(4)
    yield ('long', f'Wat is de groepsnaam in de rij {names[i]}? Antwoord met alleen die naam, gevolgd '
           'door een spatie en dan precies onderstaande acht zinnen, zonder extra tekst. '+paragraph,
           [('Daglijst', list(zip(names, colors)), 0)], colors[i]+' '+paragraph, None)


def run(name, goal, screens, expected, fault):
    apps = [s[0] for s in screens]
    pages = [render(*s) for s in screens]
    server = TrialServer(fault)
    brain = live.Brain(lambda: server)
    brain.wide_answers = True
    task = dict(run=uuid.uuid4().hex, goal=goal, mode='assist', vision=True, task=True,
                fastView=True, fullBrief=True, apps=apps, ahead=True)
    pos, last, path, answer = 0, '', [], ''
    begin = time.monotonic()
    error = None
    try:
        for tick in range(1, 8):
            choices = [dict(type='app', label=a) for i, a in enumerate(apps) if i != pos]
            msg = dict(task, current=pos, tick=tick, last=last, options=choices)
            d = brain.step(msg, [pages[pos]], lambda: False)
            action = d['action']
            path.append((tick, pos, action, brain.task.cause, round(time.monotonic()-begin, 3)))
            if action == 'wait':
                last = 'Wacht op de app'
                continue
            if action == 'choose':
                assert d['index'] == 1 and len(apps) == 2
                pos = 1-pos
                last = progress.receipt('app', apps[pos], '', apps[pos])
                continue
            answer = d['answer']
            break
    except live.LiveError as exc:
        error = type(exc).__name__
    finally:
        brain.close()
    complete = bool(path and path[-1][2] == 'done' and answer == expected
                    and {step[1] for step in path} == set(range(len(apps))))
    recovery = bool(server.injected and complete and not any(
        tick > server.injected and action == 'choose' for tick, _, action, _, _ in path))
    return dict(case=name, channel='simulation with real Codex', goal=goal, expected=expected,
                path=path, actual=answer, error=error, injected=server.injected, fault=fault,
                success=recovery if fault else complete)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--model', required=True, action='store_true')
    cli.add_argument('--seed', type=int, default=random.SystemRandom().getrandbits(32))
    args = cli.parse_args()
    passed = True
    for case in examples(random.Random(args.seed)):
        result = run(*case)
        print(json.dumps(dict(seed=args.seed, **result)), flush=True)
        passed &= result['success']
    raise SystemExit(0 if passed else 1)
