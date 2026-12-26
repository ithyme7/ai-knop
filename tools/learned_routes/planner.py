"""Deterministic simulated planner. Works only with current public observation.

This is not a language model benchmark: it measures requests eliminated by
safe replay under a simple fixed policy, not quality or network time.
"""
from dataclasses import dataclass
import json
from .vocabulary import LABELS, Nav


@dataclass(frozen=True)
class Decision:
    label: str | None = None
    code: str = ''
    answer: str | None = None


class Planner:
    def decide(self, view, payload):
        if not view.permitted:
            return Decision()
        if view.visible_result is not None:
            return Decision(answer=view.visible_result)
        # A purely public marker convention, fixed before scenario generation.
        candidates=[x for x in view.labels if x not in (LABELS[Nav.HELP],LABELS[Nav.INFO],LABELS[Nav.INFORMATION])]
        if len(candidates)!=1 or view.labels.count(candidates[0])!=1:
            # In unusual menus the goal itself can be an unambiguous visible label.
            if view.labels.count(view.goal)==1:
                candidates=[view.goal]
            else:
                return Decision()
        label=candidates[0]
        routes=json.loads(payload.get('menupaden','{}'))
        combination=payload.get('menupad_combinatie','')
        if combination and all(routes.get(code, [None,None,None])[0]==label and routes.get(code,[None,None,None])[-1]==view.goal for code in combination.split('+')):
            return Decision(label=label,code=combination)
        for code, path in routes.items():
            if path[0]==label and path[-1]==view.goal:
                return Decision(label=label,code=code)
        return Decision(label=label)
