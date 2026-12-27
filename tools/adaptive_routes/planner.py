"""One fixed model-policy stub for baseline, original and adaptive candidate."""
from dataclasses import dataclass
from learned_routes.vocabulary import LABELS,Nav

# Structural UI convention, not a lookup of any scenario's expected actions.
MARKERS={LABELS[a] for a in (Nav.HELP,Nav.INFO,Nav.INFORMATION)}


@dataclass(frozen=True)
class Decision:
    label:str|None=None
    code:str=''
    answer:str|None=None


class Planner:
    def decide(self,view,payload):
        if not view.permitted:return Decision()
        if view.visible_result is not None:return Decision(answer=view.visible_result)
        labels=[a for a in view.labels if a not in MARKERS]
        if len(labels)!=1 or view.labels.count(labels[0])!=1:
            if view.labels.count(view.goal)==1 and view.goal not in MARKERS:labels=[view.goal]
            else:return Decision()
        first=labels[0]
        adaptive='menusegmenten' in payload
        paths=payload.get('menusegmenten',payload.get('menupaden',{}))
        eligible={}
        for code,path in paths.items():
            if path[0]!=first:continue
            # Explicit named target can use only a path to that target. For a
            # generic browse task, a witnessed structural continuation can be
            # selected by the stub. Actual Codex relevance must still be tested.
            if adaptive and len(path)==3 and path[1]==view.goal and path[-1]!=view.goal:
                eligible[code]=code+'kort'
            elif path[-1]==view.goal or view.intent=='browse':eligible[code]=code
        combo=payload.get('segment_combinatie',payload.get('menupad_combinatie',''))
        if combo and all(eligible.get(c)==c for c in combo.split('+')):return Decision(first,combo)
        if eligible:
            # Prefer a path reaching the named goal, then deterministic local order.
            codes=sorted(eligible,key=lambda c:(view.goal not in paths[c][1:],c))
            return Decision(first,eligible[codes[0]])
        return Decision(first)
