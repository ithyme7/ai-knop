"""Exact-intent replay prototype; never enable on Android as-is.

The caller supplies a trusted, explicitly authorized read-only intent, fresh
observations, a serialized actuator and an independent completion verifier.
No text, result, coordinates or user instructions live in the cache.
"""
from dataclasses import dataclass
import time
from learned_routes.observation import Screen
from learned_routes.journal import Executed, Outcome
from learned_routes.scope import Scope
from learned_routes.vocabulary import Nav, includes, valid_mask

MAX_STEPS = 12
TTL = 7 * 86400
TASK_TTL = 120


@dataclass(frozen=True)
class Intent:
    scope: Scope
    destination: Nav

    def __post_init__(self):
        if type(self.scope) is not Scope or type(self.destination) is not Nav:
            raise ValueError("trusted structured navigation intent required")


@dataclass(frozen=True)
class Step:
    shape: int
    action: Nav
    marker: Nav

    def __post_init__(self):
        if (not valid_mask(self.shape) or type(self.action) is not Nav
                or type(self.marker) is not Nav or self.action is self.marker
                or not includes(self.shape, self.action)
                or not includes(self.shape, self.marker)):
            raise ValueError("invalid structural step")


@dataclass(frozen=True)
class Witness:
    intent: Intent
    steps: tuple[Step, ...]

    def __post_init__(self):
        if (type(self.intent) is not Intent or type(self.steps) is not tuple
                or not 1 <= len(self.steps) <= MAX_STEPS
                or any(type(s) is not Step for s in self.steps)
                or len({s.shape for s in self.steps}) != len(self.steps)
                or len({s.action for s in self.steps}) != len(self.steps)
                or self.steps[-1].action is not self.intent.destination):
            raise ValueError("invalid or non-terminal exact route")


class Recorder:
    """Volatile trusted observation log. Publish only after separate proof."""
    def __init__(self, intent, initial):
        self.intent = intent
        self.current = initial
        self.token = object()
        self.steps = []
        self.ticks = []
        self.closed = type(initial) is not Screen or not initial.shape or initial.scope != intent.scope

    def observe(self, receipt, after, marker):
        before = self.current
        if (self.closed or len(self.steps) >= MAX_STEPS or type(receipt) is not Executed
                or receipt.accepted is not True or receipt.generation is not before.generation
                or (receipt.scope, receipt.window, receipt.tick, receipt.source)
                   != (before.scope, before.window, before.tick, before.shape)
                or type(after) is not Screen or not after.next_to(before)
                or not after.plain or (not after.shape and not after.evidence)):
            self.closed = True
            return False
        try:
            step = Step(before.shape, receipt.action, marker)
        except ValueError:
            self.closed = True
            return False
        if (after.shape == before.shape or after.shape in {s.shape for s in self.steps}
                or receipt.action in {s.action for s in self.steps}):
            self.closed = True
            return False
        self.steps.append(step)
        self.ticks.append(before.tick)
        self.current = after
        return True

    def finish(self, proof):
        valid = (not self.closed and self.current.evidence is True
                 and type(proof) is Outcome and proof.task is self.token
                 and proof.tick == self.current.tick and proof.success is True
                 and proof.contributing_ticks == tuple(self.ticks))
        self.closed = True
        if not valid:
            return None
        try:
            return Witness(self.intent, tuple(self.steps))
        except ValueError:
            return None


class Cache:
    """Bounded process-local prototype; conflicts resolved only by fresh observations."""
    def __init__(self, clock=time.monotonic, capacity=64):
        if type(capacity) is not int or not 1 <= capacity <= 64:
            raise ValueError("invalid cache capacity")
        self.clock, self.capacity = clock, capacity
        self.entries = {}
        self.epoch = 0
        self.enabled = True

    def invalidate(self, enabled=True):
        self.entries.clear()
        self.epoch += 1
        self.enabled = enabled is True

    def _live(self, now):
        return {k:tuple((t,w) for t,w in variants if 0 <= now-t < TTL)
                for k,variants in self.entries.items()}

    def save(self, witness, epoch):
        if not self.enabled or type(epoch) is not int or epoch != self.epoch or type(witness) is not Witness:
            return False
        key = (witness.intent, witness.steps[0].shape)
        now = self.clock()
        self.entries = {k:v for k,v in self._live(now).items() if v}
        variants = self.entries.get(key, ())
        # Refresh only the particular witnessed path, never its siblings.
        if any(w == witness for _,w in variants):
            self.entries[key] = tuple((now if w==witness else t,w) for t,w in variants)
            return True
        if len(variants) >= 4 or sum(map(len,self.entries.values())) >= self.capacity:
            return False
        self.entries[key] = (*variants, (now,witness))
        return True

    def lookup(self, intent, initial):
        if (not self.enabled or type(intent) is not Intent or type(initial) is not Screen
                or initial.scope != intent.scope or not initial.shape):
            return ()
        return tuple(w for _,w in self._live(self.clock()).get((intent, initial.shape), ()))


class Replay:
    """Synchronous reference only. Real Android must bind the physical STOP gate."""
    def __init__(self, cache, intent, initial, cancelled):
        self.cache, self.intent, self.initial = cache, intent, initial
        self.epoch, self.cancelled = cache.epoch, cancelled
        self.started = cache.clock()
        self.routes = cache.lookup(intent, initial)
        self.remaining = self.routes
        self.current = initial
        self.position = 0
        self.closed = False

    def _active(self):
        return (not self.closed and not self.cancelled() and self.cache.enabled
                and 0 <= self.cache.clock()-self.started < TASK_TTL
                and self.cache.epoch == self.epoch and bool(self.routes)
                and self.cache.lookup(self.intent, self.initial) == self.routes)

    def advance(self, fresh, tap, scan):
        """One checked transition. Returns 'local', 'verify' or 'fallback'.
        A fresh result always goes to the independent verifier, not the cache.
        """
        if not self._active():
            self.closed = True
            return "fallback"
        s = self.current
        # Keep whole witnessed routes, never synthesize an unobserved stitch.
        matches = tuple(w for w in self.remaining if self.position < len(w.steps)
                        and w.steps[self.position].shape == fresh.shape) if type(fresh) is Screen else ()
        options = {w.steps[self.position] for w in matches}
        if len(options) != 1:
            self.closed = True
            return "fallback"
        self.remaining = matches
        step, = options
        if (type(fresh) is not Screen or fresh.generation is not s.generation
                or (fresh.scope, fresh.window, fresh.tick, fresh.shape)
                   != (s.scope, s.window, s.tick, step.shape)
                or fresh.shape != s.shape):
            self.closed = True
            return "fallback"
        action, marker = fresh.index(step.action), fresh.index(step.marker)
        if action is None or marker is None or action == marker or not self._active():
            self.closed = True
            return "fallback"
        if tap(action, marker) is not True:
            self.closed = True
            return "fallback"
        after = scan()
        self.position += 1
        if type(after) is not Screen or not after.next_to(fresh) or not self._active():
            self.closed = True
            return "fallback"
        self.current = after
        if after.evidence is True:
            self.closed = True
            return "verify"
        if not any(self.position < len(w.steps) for w in self.remaining) or not after.shape:
            self.closed = True
            return "fallback"
        return "local"
