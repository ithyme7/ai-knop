"""Minimal model-facing route hints. No scope, timestamps, screen content or evidence."""
from dataclasses import dataclass
import json
from .vocabulary import LABELS

BUDGET = 384
INSTRUCTION = ('Eerdere menuroutes [eerste knop, tussenknop, bestemming]. Kies alleen een '
               'passende padcode EN de eerste zichtbare knop; anders lege code. '
               'Bij afwijking stopt het pad. Verifieer het resultaat zelf.')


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

    def schema(self):
        return {'type': 'string', 'enum': ['', *(code for code, _ in self.entries)]}

    def payload(self):
        if not self.entries:
            return {}
        return {'menupaden': self.summary().decode('utf-8'), 'menupad_instructie': INSTRUCTION}

    def wire_bytes(self):
        return len(compact(self.payload())) + len(compact({'menupad': self.schema()})) if self.entries else 0

    def select(self, code, action):
        for name, route in self.entries:
            if type(code) is str and name == code and action is route.first:
                return route
        return None
