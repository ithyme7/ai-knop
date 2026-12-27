"""Experimental, single-owner whole-witness suffix lookup and task authorization.

A typed read-only intent may be issued by the trusted command router, or by
one explicitly selected offer on a trusted read-only task. No production
intent parser, permission grant, or physical Android actuator is supplied.
"""
from dataclasses import dataclass
from .replay import Cache, Intent, Replay, Witness, TTL, TASK_TTL
from learned_routes.journal import Executed
from learned_routes.observation import Screen
from learned_routes.vocabulary import Nav

MAX_VARIANTS = 4
MAX_OFFERS = 4


class SuffixCache(Cache):
    """Derive suffixes from independently witnessed whole routes, never stitch."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._index = {}
        self._targets = {}

    def invalidate(self, enabled=True):
        super().invalidate(enabled)
        self._index.clear()
        self._targets.clear()

    def save(self, witness, epoch):
        accepted = super().save(witness, epoch)
        if accepted:
            index = {}
            targets = {}
            for variants in self.entries.values():
                for seen, whole in variants:
                    for offset, step in enumerate(whole.steps):
                        key = (whole.intent, step.shape)
                        # Precompile immutable suffix once when memory changes,
                        # avoiding allocations on every fresh observation.
                        suffix = Witness(whole.intent, whole.steps[offset:])
                        index.setdefault(key, []).append((seen, suffix))
                        targets.setdefault((whole.intent.scope, step.shape),set()).add(whole.intent.destination)
            self._index = index
            self._targets = targets
        return accepted

    def lookup(self, intent, initial):
        if (not self.enabled or type(intent) is not Intent or type(initial) is not Screen
                or initial.scope != intent.scope):
            return ()
        shape = initial.shape
        if not shape:
            return ()
        now = self.clock()
        routes = []
        # At most 64 underlying witnesses, individually expiring.
        for seen, suffix in self._index.get((intent, shape), ()):
            if not 0 <= now-seen < TTL:
                continue
            if suffix not in routes:
                routes.append(suffix)
                if len(routes) > MAX_VARIANTS:
                    return ()
        return tuple(routes)

    def targets(self, screen):
        if type(screen) is not Screen:
            return ()
        shape = screen.shape
        if not shape:
            return ()
        candidates = self._targets.get((screen.scope,shape),())
        return tuple(sorted((target for target in candidates
                             if self.lookup(Intent(screen.scope,target),screen)),key=int))


@dataclass(frozen=True)
class Offer:
    """No app/profile IDs, raw text, result data or frame details in model payload."""
    code: int
    target: Nav
    first: Nav
    max_steps: int


@dataclass(frozen=True, repr=False)
class Ticket:
    screen: Screen
    epoch: int
    offers: tuple[Offer, ...]


class ReadTask:
    """One explicit model authorization, exact read-only target and causal history."""
    def __init__(self, cache, initial, cancelled, *, read_only, named=None):
        self.cache, self.current, self.cancelled = cache, initial, cancelled
        self.epoch = cache.epoch
        self.started = cache.clock()
        self.intent = named if (type(named) is Intent and type(initial) is Screen and named.scope == initial.scope) else None
        self.closed = (read_only is not True or type(initial) is not Screen
                       or not initial.trusted or (named is not None and self.intent is None))
        self.ticket = None
        self.authorized = self.intent is not None
        self.attempted = set()
        self.actions = set()
        self.shapes = set()

    def active(self):
        return (not self.closed and not self.cancelled() and self.cache.enabled
                and self.cache.epoch == self.epoch
                and 0 <= self.cache.clock()-self.started < TASK_TTL)

    def reject(self):
        self.closed = True
        self.ticket = None

    def _routes(self, intent):
        # If any plausible whole suffix would repeat an action or a structural
        # screen already visited this task, refuse all such replay.
        routes = self.cache.lookup(intent,self.current)
        if any(self.actions & {s.action for s in w.steps}
               or self.shapes & {s.shape for s in w.steps} for w in routes):
            return ()
        return routes

    def _offer(self, intent, code):
        routes = self._routes(intent)
        starts = {w.steps[0] for w in routes}
        if len(starts) != 1:
            return None
        first, = starts
        return Offer(code,intent.destination,first.action,max(len(w.steps) for w in routes))

    def issue(self):
        if not self.active() or self.authorized or self.ticket is not None:
            return None
        offers = []
        for target in self.cache.targets(self.current):
            offer = self._offer(Intent(self.current.scope,target),len(offers)+1)
            if offer:
                offers.append(offer)
        # Too many plausible destinations: don't silently omit candidates.
        if not offers or len(offers)>MAX_OFFERS:
            return None
        self.ticket = Ticket(self.current,self.epoch,tuple(offers))
        return self.ticket

    def authorize(self, ticket, code, target, first):
        # Consume authorization ticket once even on a malformed/stale reply.
        if ticket is not self.ticket or ticket is None:
            return False
        self.ticket = None
        if (not self.active() or self.authorized or ticket.epoch != self.epoch
                or ticket.screen is not self.current or type(code) is not int
                or type(target) is not Nav or type(first) is not Nav):
            return False
        chosen = next((o for o in ticket.offers if o.code==code),None)
        intent = Intent(self.current.scope,target)
        if (chosen is None or chosen.target is not target or chosen.first is not first
                or self._offer(intent,code) != chosen):
            return False
        self.intent,self.authorized = intent,True
        return True

    def observe(self, receipt, after):
        # Both ordinary planner and guarded replay must report actual accepted
        # receipts and causal, trusted next frames. Any lost causality closes
        # the capability, not merely one suffix.
        before = self.current
        self.ticket = None
        if (not self.active() or type(receipt) is not Executed or receipt.accepted is not True
                or receipt.generation is not before.generation
                or (receipt.scope,receipt.window,receipt.tick,receipt.source)
                   != (before.scope,before.window,before.tick,before.shape)
                or before.index(receipt.action) is None
                or type(after) is not Screen or not after.next_to(before)):
            self.reject()
            return False
        self.shapes.add(before.shape)
        self.actions.add(receipt.action)
        self.current = after
        return True

    def arm(self):
        if not self.active() or not self.authorized or not self.current.shape:
            return None
        key = (self.current.generation,self.current.tick)
        if key in self.attempted:
            return None
        self.attempted.add(key)
        routes = self._routes(self.intent)
        if not routes or len({w.steps[0] for w in routes})!=1:
            return None
        # Whole witnesses only; re-entry is separately gated by causal history.
        return Replay(self.cache,self.intent,self.current,lambda:not self.active())
