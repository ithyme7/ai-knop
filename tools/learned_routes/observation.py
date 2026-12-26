"""Trusted observation boundary. Nothing here accepts text content or coordinates."""
from dataclasses import dataclass
from .scope import Scope, positive_code
from .vocabulary import Nav, mask


@dataclass(frozen=True, repr=False)
class Screen:
    scope: Scope | None
    window: int
    tick: int
    controls: tuple[Nav, ...]
    generation: object
    plain: bool = True
    evidence: bool = False
    permitted: bool = True
    pending_read: bool = True

    @property
    def trusted(self):
        return (type(self.generation) is object and type(self.scope) is Scope and type(self.window) is int
                and 0 <= self.window <= 2147483647 and positive_code(self.tick)
                and self.permitted is True and self.pending_read is True)

    @property
    def shape(self):
        if (not self.trusted or self.plain is not True or self.evidence is not False
                or type(self.controls) is not tuple or len(self.controls) > 16):
            return 0
        return mask(self.controls)

    def index(self, code):
        if not self.shape or type(code) is not Nav:
            return None
        return self.controls.index(code) + 1 if code in self.controls else None

    def next_to(self, previous):
        return (self.trusted and previous.trusted and self.scope == previous.scope
                and self.generation is previous.generation
                and self.window == previous.window and self.tick == previous.tick + 1)
