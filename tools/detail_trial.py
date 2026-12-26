"""Opt-in Codex comparison over fictional, reordered Android content rows."""
import argparse
import random
import re
import time
import uuid

from route_trial import live, progress, render


def fixture(seed):
    rng = random.Random(seed)
    codes = rng.sample(range(151, 990), 4)
    paintings = rng.sample(range(21, 86), 4)
    rooms = [2, 4, 1, 3]
    # The largest collection is ineligible. List positions carry no rank.
    highest = paintings.index(max(paintings))
    rooms[highest], rooms[0] = rooms[0], rooms[highest]
    rows = {f'Expo {k}': (art, size) for k, art, size in zip(codes, paintings, rooms)}
    art, code = max((art, k) for k, art, size in zip(codes, paintings, rooms) if size >= 3)
    order = list(rows)
    rng.shuffle(order)
    details = {name: render(name, [('Schilderijen', str(n)), ('Zalen', str(m))], j)
               for j, (name, (n, m)) in enumerate(rows.items())}
    lists = []
    for j in range(len(order)):
        titles = order[j:] + order[:j]
        frame = render('Tentoonstellingen', [(t, 'Details') for t in titles], j)
        targets = [dict(type='review', label=t, rect=[37, 207+183*i, 962, 367+183*i], content=True)
                   for i, t in enumerate(titles)]
        lists.append((frame, targets))
    return lists, details, [code, art, sum(paintings)]


def trial(seed):
    if not __debug__:
        raise SystemExit('Enable assertions to grade the trial')
    goal = ('Open de detailpagina van elk van de vier tentoonstellingen in Gids. '
            'Vergelijk de tentoonstellingen met minstens drie zalen. Welke heeft de meeste schilderijen? '
            'Geef het tentoonstellingsnummer van de winnaar, het aantal schilderijen daar, en het totale '
            'aantal schilderijen van alle vier tentoonstellingen samen. Geef die drie getallen in volgorde.')
    lists, details, expected = fixture(seed)
    seen, calls = set(), []

    class Phone(live.PhoneServer):
        def structured(self, data, imgs, *args, **kwargs):
            assert len(imgs) == 1
            reply = super().structured(data, imgs, *args, **kwargs)
            calls.append(data['beurt'])
            for name, image in details.items():
                if imgs[0] == image:
                    seen.add(name)
            return reply

    engine = live.Brain(Phone)
    key = uuid.uuid4().hex
    common = [dict(type='search', label='Zoeken in deze app'), dict(type='back', label='Eén scherm terug')]
    detail = last = ''
    returns = shortcuts = 0
    started = time.monotonic()
    try:
        for tick in range(1, 19):
            image, rows = (details[detail], []) if detail else lists[returns % len(lists)]
            options = rows + common
            op = dict(mode='assist', task=True, vision=True, fastView=True, ahead=True,
                      run=key, tick=tick, goal=goal, apps=['Gids'], current=0, options=options, last=last)
            result = engine.step(op, [image], lambda: False)
            action = result['action']
            print(tick, 'detail' if detail else 'list', action,
                  'local' if result['local'] else 'model', len(seen), flush=True)
            if action == 'done':
                break
            if action == 'wait':
                last = 'Wacht op de app'
                continue
            assert action == 'choose' and 1 <= result['index'] <= len(options) and not result['value']
            option = options[result['index']-1]
            last = progress.receipt(option['type'], option['label'], '', 'Gids')
            if detail:
                assert option['type'] == 'back' and not result['local']
                returns += 1
                detail = ''
            else:
                assert option['type'] == 'review'
                detail = option['label']
                if result['local']:
                    assert detail not in seen and returns > 0
                    shortcuts += 1
        elapsed = round(time.monotonic()-started, 3)
        got = list(map(int, re.findall('[0-9]+', result['answer'])))
        print('decisions', len(calls), 'shortcuts', shortcuts, 'returns', returns, 'seconds', elapsed)
        print('expected', expected, 'received', got)
        assert action == 'done' and got == expected and seen == set(details)
        print('OK | all four details read and three results independently checked')
    finally:
        engine.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', action='store_true', required=True, help='Use real Codex quota')
    parser.add_argument('--seed', type=int, default=26122605)
    trial(parser.parse_args().seed)
