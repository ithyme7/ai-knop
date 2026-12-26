"""Minimal model-facing route hints. No scope, timestamps, screen content or evidence."""
from dataclasses import dataclass
import json
from .vocabulary import LABELS

BUDGET = 384
INSTRUCTION = ('Eerdere menuroutes [eerste knop, tussenknop, bestemming]. Kies alleen een '
               'passende padcode EN de eerste zichtbare knop; anders lege code. '
               'Bij afwijking stopt het pad. Verifieer het resultaat zelf. '
               'Kies de combinatiecode alleen als beide routes passend zijn.')


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


@dataclass(frozen=True, repr=False)
class Offer:
    entries: tuple

    @classmethod
    def build(cls, routes):
        selected = []
        for route in routes:
            code = 'pad' + str(len(selected)+1)
            candidate = cls(tuple(selected + [(code, route)]))
            if len(candidate.summary()) <= BUDGET:
                selected.append((code, route))
            if len(selected) == 2:
                break
        return cls(tuple(selected))

    def summary(self):
        return compact({code: [LABELS[r.first], LABELS[r.second], LABELS[r.third]]
                        for code, r in self.entries})

    def combination(self):
        if len(self.entries) != 2:
            return ''
        (a, r), (b, s) = self.entries
        if (r.source == s.source and r.first is s.first and r.third is s.third
                and r.last == s.last and r.marker is s.marker
                and r.middle != s.middle and r.second is not s.second):
            return a+'+'+b
        return ''

    def schema(self):
        codes = ['', *(code for code, _ in self.entries)]
        if self.combination():
            codes.append(self.combination())
        return {'type': 'string', 'enum': codes}

    def payload(self):
        if not self.entries:
            return {}
        payload = {'menupaden': self.summary().decode('utf-8'), 'menupad_instructie': INSTRUCTION}
        if self.combination():
            payload['menupad_combinatie'] = self.combination()
        return payload

    def wire_bytes(self):
        return len(compact(self.payload())) + len(compact({'menupad': self.schema()})) if self.entries else 0

    def select(self, code, action):
        for name, route in self.entries:
            if type(code) is str and name == code and action is route.first:
                return route
        return None

    def selected_paths(self, code, action):
        selected = self.select(code, action)
        if selected is not None:
            return (selected,)
        if self.combination() and type(code) is str and code == self.combination():
            paths = tuple(route for _, route in self.entries)
            if all(action is route.first for route in paths):
                return paths
        return ()
