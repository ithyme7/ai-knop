"""Per-task volatile learning. Only a separate, contributing outcome releases a route."""
from dataclasses import dataclass
from .observation import Screen
from .route import Route
from .vocabulary import Nav


@dataclass(frozen=True, repr=False)
class Executed:
    tick: int
    action: Nav
    accepted: bool
    generation: object
    scope: object
    window: int
    source: int

    @classmethod
    def on(cls, screen, action, accepted):
        return cls(screen.tick, action, accepted, screen.generation, screen.scope,
                   screen.window, screen.shape)


@dataclass(frozen=True, repr=False)
class Outcome:
    # The independent application verifier must bind this to the actual task
    # and final observation, not to the model's completion claim.
    task: object
    tick: int
    success: bool
    contributing_ticks: tuple[int, ...]


class Journal:
    def __init__(self, first, token):
        self.current = first
        self.token = token
        self.rows = []
        self.ticks = []
        self.pending = None
        self.closed = not first.shape

    def abandon(self):
        self.closed = True
        self.pending = None
        self.rows.clear()
        self.ticks.clear()

    def executed(self, receipt):
        if (self.closed or self.pending is not None or len(self.rows) >= 3
                or type(receipt) is not Executed or receipt.accepted is not True
                or receipt.generation is not self.current.generation
                or receipt.scope != self.current.scope
                or type(receipt.window) is not int or receipt.window != self.current.window
                or type(receipt.source) is not int or receipt.source != self.current.shape
                or type(receipt.tick) is not int or receipt.tick != self.current.tick
                or self.current.index(receipt.action) is None):
            self.abandon()
            return False
        self.pending = receipt
        return True

    def observe(self, screen):
        old = self.current
        self.current = screen
        receipt = self.pending
        self.pending = None
        if (self.closed or receipt is None or not screen.next_to(old)
                or screen.shape == old.shape or screen.shape in (row[0] for row in self.rows)):
            self.abandon()
            return False
        # First two transitions must lead to another pure menu; last
        # must lead to an independently verifiable read result.
        if len(self.rows) < 2 and not screen.shape:
            self.abandon()
            return False
        if len(self.rows) == 2 and (screen.evidence is not True or screen.shape):
            self.abandon()
            return False
        self.rows.append((old.shape, receipt.action))
        self.ticks.append(old.tick)
        return True

    def finish(self, outcome):
        route = None
        if (not self.closed and len(self.rows) == 3 and self.pending is None
                and type(outcome) is Outcome and outcome.task is self.token
                and type(outcome.tick) is int and outcome.tick == self.current.tick
                and outcome.success is True and type(outcome.contributing_ticks) is tuple
                and all(type(t) is int for t in outcome.contributing_ticks)
                and outcome.contributing_ticks == tuple(self.ticks)
                and self.current.evidence is True):
            route = Route.from_rows(self.rows)
        self.abandon()
        return route
