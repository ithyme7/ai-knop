"""Codex, an interrupted reading task and several plausible wrong routes.

Uses fictional screens. The planner can revisit any page, drill into a
card, see an unrelated tab or choose a tab from the overview. A swipe or
tap counts only when the simulated destination changes as requested.
No device UI, actual tab, website or personal data is used.
"""
import argparse
import json
import random
import time
import uuid

from rejoin_trial import example, grade
from route_trial import render, live, progress


class Catalog:
    def __init__(self, seed):
        self.goal, self.pages, self.names, self.expected = example(seed)
        self.rng = random.Random(seed+1)
        self.mode = 'list'
        self.pos = self.detail = 0
        self.style = self.rng.randrange(4)
        self.cache = {}

    def scene(self, readouts):
        title, values, rows = self.pages[self.pos]
        targets = []
        def item(name, rect, area=1, key='detail', ordinal=0):
            option = dict(type='review', label=name, rect=rect, role=4 if area==1 else 1)
            if area==1:
                option.update(content=True)
            targets.append((option, area, key, ordinal))
        def scroll(delta):
            label = 'Omlaag' if delta>0 else 'Omhoog'
            targets.append((dict(type='scroll',label=label), 1, 'scroll', delta))
        def back():
            targets.append((dict(type='back',label='Eén scherm terug'), 0, 'back', 0))
        if self.mode!='tabs':
            item('Tabbladen', [392,39,616,96], 3, 'tabs')
            item('Volgend tabblad', [645,39,983,96], 3, 'swap')
        if self.mode=='list':
            for j,(label,_) in enumerate(values):
                item(label, rows[1+2*j][:4], 1, 'detail', j)
            if self.pos>0:scroll(-1)
            if self.pos+1<len(self.pages):scroll(1)
            notes = readouts[self.pos]
        elif self.mode=='detail':
            title = 'Details'
            values = [values[self.detail]]
            notes = []
            back()
        elif self.mode=='other':
            title, values = 'Sportnieuws', [('Kampioenschap', 'Ronde 4')]
            notes = []
            back()
        else:
            title, values = 'Tabbladen', [('Gids','Overzicht'), ('Sportnieuws','Vandaag')]
            notes = []
            item('Gids',[37,207,962,367],3,'catalog')
            item('Sportnieuws',[37,390,962,550],3,'news')
            back()
        self.rng.shuffle(targets)
        key = (self.mode,self.pos,self.detail)
        if key not in self.cache:
            self.cache[key] = render(title,values,self.style,tabs=self.mode!='tabs')
        return targets, self.cache[key], notes

    def execute(self, target):
        option,_,kind,value = target
        if kind=='scroll':
            self.pos += value
        elif kind=='detail':
            self.detail = value
            self.mode = 'detail'
        elif kind=='swap':
            self.mode = 'list' if self.mode=='other' else 'other'
        elif kind=='tabs':
            self.mode = 'tabs'
        elif kind in ('back','catalog'):
            self.mode = 'list'
        elif kind=='news':
            self.mode = 'other'
        else:
            raise ValueError('Unknown destination')
        return progress.receipt(option['type'],option['label'],'','Gids')


def trial(seed, passive_only=False, native=False, restart=True):
    app = Catalog(seed)
    readouts = [p[2] for p in app.pages]
    device = None
    if native:
        from readout_trial import pair
        from trial_transport import InstalledSession
        device = pair(seed,repeats=5,cards=True)
        readouts = device.pop('pages')
        brain = InstalledSession(device['version'])
    else:
        brain = live.Brain()
        brain.wide_answers = True
    if passive_only:
        readouts = [[rows[i] for i in [0,2,4,6]] for rows in readouts]
    base = dict(run=uuid.uuid4().hex,goal=app.goal,apps=['Gids'],current=0,mode='assist',
                task=True,fastView=True,ahead=True,vision=True)
    path, last, answer, rejoined = [], '', '', 0
    start = time.monotonic()
    try:
        for tick in range(1,14):
            if restart and app.mode=='list' and app.pos==2 and not rejoined:
                brain.reconnect()
                rejoined = tick
            choices, image, rows = app.scene(readouts)
            op = dict(base, tick=tick, last=last, options=[t[0] for t in choices],
                      regions=[0 if passive_only and t[2]=='scroll' else t[1] for t in choices])
            if rows:
                op['readout'] = rows
            before = time.monotonic()
            result = brain.step(op,[image],lambda:False)
            action = result['action']
            choice = choices[result['index']-1] if action=='choose' else None
            path.append([app.pos, action, app.mode, choice and choice[2],
                         round(1000*(time.monotonic()-before)), result.get('local', False)])
            if choice:
                last = app.execute(choice)
            elif action=='wait':
                last = 'Wacht op de app'
            else:
                answer = result.get('answer','')
                break
    finally:
        brain.close()
    return dict(seed=seed, channel='generated interactive catalogue with Codex', native=device,
                goal=app.goal, expected=app.expected, answer=answer, path=path, restart=rejoined,
                passive_only=passive_only, actions=sum(p[1]=='choose' for p in path),
                tab_actions=sum(p[3] in ('tabs','swap','catalog','news') for p in path),
                model_rounds=sum(not p[5] for p in path),
                elapsed_ms=round(1000*(time.monotonic()-start)),
                verified=grade(path,app.names,answer,app.expected) and (not restart or bool(rejoined)))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', action='store_true', required=True)
    parser.add_argument('--seed', type=int)
    parser.add_argument('--passive-only', action='store_true',help='Use 12.2 observations, without scrolling regions or link text')
    parser.add_argument('--native', action='store_true')
    parser.add_argument('--no-restart', action='store_true')
    args = parser.parse_args()
    seed = args.seed if args.seed is not None else random.SystemRandom().getrandbits(32)
    result = trial(seed,args.passive_only,args.native,not args.no_restart)
    print(json.dumps(result,ensure_ascii=False))
    raise SystemExit(0 if result['verified'] else 1)
