"""A complete witnessed path: three taps, two conditional follow-ups."""
from dataclasses import dataclass
from .vocabulary import Nav, includes, valid_mask


@dataclass(frozen=True)
class Route:
    source: int
    first: Nav
    middle: int
    second: Nav
    last: int
    third: Nav
    marker: Nav

    def __post_init__(self):
        shapes = (self.source, self.middle, self.last)
        actions = (self.first, self.second, self.third)
        if (not all(valid_mask(s) for s in shapes) or len(set(shapes)) != 3
                or not all(type(a) is Nav for a in (*actions, self.marker))
                or len(set((*actions, self.marker))) != 4
                or not all(includes(s, a) and includes(s, self.marker)
                           for s, a in zip(shapes, actions))
                or includes(self.source, self.second)
                or includes(self.source | self.middle, self.third)):
            raise ValueError('invalid structural route')

    @classmethod
    def from_rows(cls, rows):
        (src, a), (mid, b), (last, c) = rows
        for marker in Nav:
            try:
                return cls(src, a, mid, b, last, c, marker)
            except ValueError:
                continue
        return None

    def values(self):
        return (self.source, int(self.first), self.middle, int(self.second),
                self.last, int(self.third), int(self.marker))

    @classmethod
    def decode(cls, values):
        if len(values) != 7 or any(type(v) is not int for v in values):
            raise ValueError('invalid route encoding')
        a, b, c, d, e, f, g = values
        return cls(a, Nav(b), c, Nav(d), e, Nav(f), Nav(g))
