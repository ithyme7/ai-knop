"""Restart the real planner after a fixed, unsuccessful navigation prefix.

Fictional pages and model quota only. The prefix is a reproducible fault
injection. All decisions after reconnection use Codex. The verifier checks
the actual answer against the generator, independently of planner claims.
"""
import argparse
import json
import random
import time
import uuid

from rejoin_trial import example, grade
from route_trial import render, live, progress


def verify(path, names, answer, expected):
    # A reading task has no requested final location. Require all three
    # source views and preserve the true terminal event, even on the filler.
    if not {0, 2, 3}.issubset(p[0] for p in path):
        return False
    return grade([(max(0,p[0]-1), p[1]) for p in path], names, answer, expected)


class Prefix(live.PhoneServer):
    def __init__(self, path):
        super().__init__()
        self.path = path

    def structured(self, request, images, cancel, schema, effort='low'):
        n = request['beurt']
        label = 'Omlaag' if self.path[n] > self.path[n-1] else 'Omhoog'
        target = next(o for o in request['opties'] if o['label'] == label)
        answer = dict(action='choose', index=target['index'], answer='Verder.',
                      bewijs=[0], x=0, y=0, value='', na_openen='')
        if n == 1:
            answer.update(doelen=[dict(resultaat='De drie gevraagde waarden in volgorde',
                                      app='Gids', soort='lezen')], eindplek='')
        return json.dumps({k:answer[k] for k in schema['required']})


def trial(seed, loops=4, replay_only=False):
    rng = random.Random(seed+1)
    goal, pages, names, expected = example(seed)
    images = [[render(title, rows, style) for style in range(4)] for title, rows, _ in pages]
    # The third distinct page becomes available only at the end of the
    # detour. In the repeated view, vary the surrounding pixels and layout.
    # Keep the first view unique: insert a fourth filler at position 1.
    title, rows = 'Overzicht', [('Agenda', 'Open dagen'), ('Gids', 'Meer informatie')]
    filler = (title, rows, [[40, 100, 800, 156, 1, title], [58, 240, 560, 296, 0, 'Agenda'],
                            [58, 304, 564, 347, 0, 'Open dagen']])
    pages.insert(1, filler)
    images.insert(1, [render(title, rows, style) for style in range(4)])
    prefix = [0, 1]+[2, 1]*loops+[2, 3]
    # The deterministic prefix goes 0→1→2→1→2…→3. Preserve the final
    # destination for validation after the reconnect, not the prefix.
    brain = live.Brain(lambda: Prefix(prefix))
    brain.wide_answers = True
    meta = dict(goal=goal, run=uuid.uuid4().hex, mode='assist', apps=['Gids'],
                current=0, task=True, vision=True, fastView=True, ahead=True)
    pos, last, answer, observed = 0, '', '', []
    path = []
    start, recovered = time.monotonic(), None
    try:
        for tick in range(1,len(prefix)+10):
            scripted = tick<len(prefix)
            if scripted:
                assert pos == prefix[tick-1]
            elif recovered is None:
                assert pos==3 and brain.server.objectives.proofs==[0]
                brain.factory = live.PhoneServer
                brain.reconnect()
                recovered = time.monotonic()
                observed = list(brain.server.observed.excerpts)
                if replay_only:
                    return dict(scripted=len(prefix)-1, retained=observed, first=1 in observed)
            choices = []
            if pos>0:
                choices.append(dict(type='scroll', label='Omhoog'))
            if pos<3:
                choices.append(dict(type='scroll', label='Omlaag'))
            rng.shuffle(choices)
            packet = dict(meta, last=last, options=choices, tick=tick, readout=pages[pos][2])
            before = time.monotonic()
            result = brain.step(packet, [images[pos][(tick//3)%4]], lambda: False)
            action = result['action']
            label = choices[result['index']-1]['label'] if action=='choose' else ''
            path.append([pos, action, label, int(1000*(time.monotonic()-before)), scripted,
                         result.get('local', False)])
            if action=='choose':
                pos += 1 if label=='Omlaag' else -1
                last = progress.receipt('scroll', label, '', 'Gids')
            elif action=='wait':
                last = 'Wacht op de app'
            else:
                answer = result.get('answer', '')
                break
    finally:
        brain.close()
    if recovered is None:
        raise AssertionError('The fixture failed before reconnection')
    steps = [p for p in path if not p[4]]
    return dict(seed=seed, channel='scripted synthetic prefix, then Codex', scripted=len(prefix)-1,
                retained=observed, goal=goal, expected=expected, answer=answer, recovery=steps,
                verified=bool(steps and verify(path,names,answer,expected)),
                model_rounds=sum(not p[5] for p in steps), actions=sum(p[1]=='choose' for p in steps),
                recovery_ms=round(1000*(time.monotonic()-recovered)),
                elapsed_ms=round(1000*(time.monotonic()-start)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--model', action='store_true', help='Use real Codex quota after replay')
    mode.add_argument('--replay-only', action='store_true', help='Local scripted prefix only')
    parser.add_argument('--seed', type=int)
    args = parser.parse_args()
    seed = args.seed if args.seed is not None else random.SystemRandom().getrandbits(32)
    result = trial(seed, replay_only=args.replay_only)
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(0 if result.get('verified', True) else 1)
