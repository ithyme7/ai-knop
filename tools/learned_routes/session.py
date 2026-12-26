"""Task-local coordinator: no terminal proof or automatic writes, ever."""
from .journal import Journal, Executed
from .offer import Offer
from .observation import Screen
from .vocabulary import Nav


class Session:
    def __init__(self, store, first, now, enabled=True):
        self.store = store
        self.epoch = store.lease() if enabled is True else None
        self.first = self.current = first
        self.token = object()
        self.journal = Journal(first, self.token)
        self.stopped = False
        self.closed = False
        self.offer = Offer(())
        self.route = None
        self.stage = 0
        self.awaiting = None
        self.now = now

    def valid(self):
        return not self.stopped and not self.closed and self.epoch is not None and self.store.lease() == self.epoch

    def stop(self):
        with self.store.lock:
            self.stopped = True
            self._discard()
            self.journal.abandon()

    def _discard(self):
        self.route = None
        self.offer = Offer(())
        self.awaiting = None

    def hints(self):
        if self.valid() and self.current is self.first and self.awaiting is None:
            self.offer = Offer.build(self.store.lookup(self.first.scope, self.first.shape, self.now, self.epoch))
        return self.offer if self.valid() else Offer(())

    def choose(self, code, action):
        """Called for the planner's first decision, not a local execution."""
        if self.valid() and self.current is self.first and self.awaiting is None:
            self.route = self.offer.select(code, action)
        self.offer = Offer(())
        self.stage = 0
        return self.route is not None

    def executed(self, receipt):
        """Receipt only after the trusted actuator accepted the current action."""
        if not self.valid():
            self._discard()
            self.journal.abandon()
            return False
        expected = None if self.route is None else (self.route.first, self.route.second, self.route.third)[self.stage]
        if self.awaiting is not None or (expected is not None and receipt.action is not expected):
            self._discard()
        if not self.journal.executed(receipt):
            self._discard()
            return False
        self.awaiting = receipt
        return True

    def observed(self, screen):
        old = self.current
        self.current = screen
        receipt = self.awaiting
        self.awaiting = None
        if not self.valid() or receipt is None or not screen.next_to(old):
            self._discard()
            self.journal.abandon()
            return False
        learned = self.journal.observe(screen)
        if not learned or self.route is None:
            self._discard()
            return False
        self.stage += 1
        if self.stage >= 3:
            self._discard()
            return False
        expected = (self.route.middle, self.route.last)[self.stage-1]
        if screen.shape != expected:
            self._discard()
            return False
        return True

    def local(self, fresh, actuator):
        """Issue at most one checked tap; callback must be synchronous and trusted.

        STOP and the store's controls share this lock. The integration must also
        serialize fresh scanning and dispatch against its own STOP/permission gate.
        The callback receives only current-frame indices, never a saved coordinate.
        """
        with self.store.lock:
            if (not self.valid() or self.route is None or self.stage not in (1, 2)
                    or self.awaiting is not None or type(fresh) is not Screen
                    or fresh != self.current):
                self._discard()
                return False
            action = (self.route.second, self.route.third)[self.stage-1]
            index, marker = fresh.index(action), fresh.index(self.route.marker)
            if index is None or marker is None or index == marker:
                self._discard()
                return False
            # Consume before calling the actuator. A failed/reentrant dispatch
            # cannot replay this opportunity.
            receipt = Executed(fresh.tick, action, True)
            if not self.executed(receipt):
                return False
            try:
                accepted = actuator(index, marker) is True
            except Exception:
                self._discard()
                self.journal.abandon()
                return False
            if not accepted or not self.valid():
                self._discard()
                self.journal.abandon()
                return False
            return True

    def finish(self, outcome, now):
        with self.store.lock:
            active = self.valid()
            self.closed = True
            self._discard()
            route = self.journal.finish(outcome)
            return bool(active and route and self.store.save(self.first.scope, route, now, self.epoch))
